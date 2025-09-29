from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Integer, Text
from ..database import db
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
import uuid
from sqlalchemy import event
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import relationship
from .client_record import ClientRecord
from sqlalchemy.orm.state import InstanceState

class PbInvoice(db.Model):
    __tablename__ = 'pb_invoices'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    client_record_id = Column(String(24), ForeignKey('client_record.id'), nullable=True)
    form_request_id = Column(UUID(as_uuid=True), ForeignKey('form_requests.id'), nullable=True)
    virtual_follow_up_id = Column(UUID(as_uuid=True), ForeignKey('virtual_follow_ups.id'), nullable=True)
    pb_invoice_id = Column(String(24), nullable=True)
    status = Column(String(length=24), nullable=True, default="unpaid")
    ic_status = Column(Boolean(), default=False)
    vf_status = Column(Boolean(), default=False)
    pb_invoice_metadata = Column(JSONB, nullable=False)
    refunded = Column(Boolean(), default=False, nullable=False)
    refunded_amount = Column(Integer(), default=0, nullable=False)
    system_generated = Column(Boolean(), default=False)
    invoice_number = Column(Text(), nullable=True)
    reminder_metadata = Column(JSONB, nullable=True)

    date_created = Column(DateTime, nullable=False)
    date_modified = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    form_request = relationship("FormRequest", back_populates="pb_invoice")
    pb_session = relationship("PbSession", back_populates="pb_invoice", uselist=False)
    virtual_follow_up = relationship("VirtualFollowUp", back_populates="pb_invoice")
    client_record = relationship("ClientRecord", back_populates="pb_invoices")
    renewal_request = relationship("RenewalRequest", back_populates="pb_invoice", uselist=False)

    def __init__(self, form_request_id=None, pb_invoice_id=None, status=None, client_record_id=None, date_created=None, date_modified=None, pb_invoice_metadata=None, system_generated=False, invoice_number=None):
        self.form_request_id = form_request_id
        self.pb_invoice_id = pb_invoice_id
        self.status = status or "unpaid"
        self.client_record_id = client_record_id
        self.date_created = date_created
        self.date_modified = date_modified
        self.pb_invoice_metadata = pb_invoice_metadata
        self.invoice_number = invoice_number

    def to_dict(self):
        from app.services import get_client_id_as_per_env
        from app.helpers.practice_better_helper import get_paid_invoice_date_amount
        pb_invoice_metadata = self.pb_invoice_metadata or {}
        total_amount = pb_invoice_metadata.get('total', {}).get('amount', '0') or '0'
        due_amount = pb_invoice_metadata.get('amountDue', {}).get('amount', '0') or '0'
        payment_date, amount_paid, invoice_created = get_paid_invoice_date_amount(pb_invoice_metadata)
        client_record_id = get_client_id_as_per_env(self.client_record_id)
        profile = self.client_record.profile if self.client_record.profile else {}
        state = profile.get("address", {}).get("region") if "address" in profile else ""
        return {
            'id': self.id,
            'form_request_id': self.form_request_id,
            'pb_invoice_id': self.pb_invoice_id,
            'virtual_follow_up_id': self.virtual_follow_up_id,
            'email': self.client_record.email if self.client_record else None,
            'state': state,
            'first_name': self.client_record.first_name if self.client_record else None,
            'last_name': self.client_record.last_name if self.client_record else None,
            'verification_status': self.client_record.is_verified(),
            'client_record_id': client_record_id,
            'pb_link': f"https://my.practicebetter.io/#/p/clients/{client_record_id}/billing/{self.pb_invoice_id}/view",
            'status': self.status,
            'refunded': self.refunded,
            'refunded_amount': self.refunded_amount,
            'ic_status': self.ic_status,
            'vf_status': self.vf_status,
            'payment_date': payment_date,
            'reminder_metadata': self.reminder_metadata,
            'invoice_number': self.invoice_number if self.invoice_number else pb_invoice_metadata.get('invoiceNumber'),
            'generated_by': "ADMIN" if self.system_generated else "PB",
            'amount_paid': amount_paid,
            'total_amount': int(total_amount)/100 if total_amount else 0,
            'due_amount': int(due_amount)/100 if due_amount else 0,
            'date_created': self.date_created.strftime("%m/%d/%Y") if self.date_created else self.created_at.strftime("%m/%d/%Y"),
            'date_modified': self.date_modified.strftime("%m/%d/%Y") if self.date_modified else self.updated_at.strftime("%m/%d/%Y"),
            'created_at': pb_invoice_metadata.get('dateCreated', self.created_at),
            'updated_at': pb_invoice_metadata.get('dateModified', self.updated_at)
        }

    @staticmethod
    def find_or_create(data):
        from app.helpers.time_zone_helper import date_formatter_for_pb
        try:
            pb_invoice = PbInvoice.query.filter_by(pb_invoice_id=data['id']).first()
            amount = data.get('amountRefunded', {}).get('amount', 0)
            if pb_invoice:
                pb_invoice.status = data.get('paymentStatus', pb_invoice.status)
                pb_invoice.date_modified = date_formatter_for_pb(data.get('dateModified'))
                pb_invoice.date_created = date_formatter_for_pb(data.get('dateCreated'))
                pb_invoice.pb_invoice_metadata = data
                pb_invoice.refunded_amount = int(amount/100)
                pb_invoice.refunded = True if amount > 0 else False
                pb_invoice.invoice_number = data.get('invoiceNumber')
                db.session.commit()

                print(f"PbInvoice updated --> {pb_invoice.id}")
                return pb_invoice
            else:
                client_record = data.get("clientRecord", {})
                client_record_id = client_record.get('id')
                if not client_record_id:
                    print(f"Error: Missing clientRecord or clientRecord id in data.")
                    return None

                client_record = ClientRecord.query.get(client_record_id)
                if not client_record:
                    from app.services import get_client
                    client_record = get_client(client_record_id)

                new_pb_invoice = PbInvoice(
                  pb_invoice_id=data.get('id'),
                  client_record_id=client_record.id,
                  status=data.get('paymentStatus'),
                  form_request_id=None,
                  date_created=date_formatter_for_pb(data.get('dateCreated')),
                  date_modified=date_formatter_for_pb(data.get('dateModified')),
                  pb_invoice_metadata=data,
                  system_generated=False,
                  invoice_number=data.get('invoiceNumber')
                )
                db.session.add(new_pb_invoice)
                db.session.commit()
                print(f"PbInvoice created --> {new_pb_invoice.id}")
                return new_pb_invoice
        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Error: {e}")
            return None

def handle_created_invoice(instance):
    from app.workers.jobs.google_sheet_job import update_ic_sheet_worker
    from app.workers.jobs.practice_better_job import update_client_tag
    from app.workers.client_record_worker import update_ghl_customer_tag_job

    if instance:
        update_client_tag.apply_async(args=[instance.client_record_id, "67a0af5e105dfa0e04807ea9"])
        update_ghl_customer_tag_job.apply_async(args=[instance.client_record_id, "sts_invoice_sent", True])

    if instance.form_request_id:
        update_ic_sheet_worker.apply_async(
            args=[instance.form_request_id, "Invoice created (only for IC)", '']
        )
        print(f"Invoice created and updated in sheet: {instance.client_record_id}")

def handle_updated_invoice(instance):
    from app.workers.jobs.google_sheet_job import update_ic_sheet_worker
    from app.workers.client_record_worker import send_emails_for_identity_verification_link
    from app.helpers.practice_better_helper import generate_invoice_summary
    from app.workers.jobs.practice_better_job import notify_zappier_for_paid_invoice
    from app.workers.jobs.practice_better_job import update_client_tag
    from app.workers.jobs.google_sheet_job import update_ygt_insurance_sheet_worker
    from app.workers.renewal_request_worker import update_renewal_request
    from app.workers.client_record_worker import update_ghl_customer_tag_job

    state: InstanceState = db.inspect(instance)

    if state.attrs.status.history.has_changes() and instance.status == "paid":
        # update_renewal_request(instance.id)
        update_renewal_request.apply_async(args=[instance.id])
        update_ghl_customer_tag_job.apply_async(args=[instance.client_record_id, "sts_invoice_paid", True])
        update_client_tag.apply_async(args=[instance.client_record_id, "67a0af8d105dfa0e0480f0c6"])

    if ( state.attrs.status.history.has_changes()
        and instance.form_request_id
        and instance.status == "paid"
        ):
        try:
            update_ygt_insurance_sheet_worker.apply_async(
                args=[str(instance.id)]
            )
            update_ic_sheet_worker.apply_async(
                args=[instance.form_request_id, "Invoice paid", '']
            )
            notify_zappier_for_paid_invoice.apply_async(
                args=[instance.client_record_id, instance.id]
            )
            send_emails_for_identity_verification_link.apply_async(
                args=[instance.client_record_id]
            )
        except Exception as e:
            print(f"Error in callback:--> {e}")

        # try:
        #     client_record = instance.client_record
        #     form_request = instance.form_request
        #     summary = generate_invoice_summary(form_request)
        #     email_placeholders = {
        #         "first_name": client_record.first_name,
        #         "medication_name": form_request.medication,
        #         "plan_duration": form_request.package.plan,
        #         "order_details": f"{form_request.medication}: {summary}",
        #         "total_amount": form_request.package.invoice_amount * 100,
        #         "invoice_number": instance.pb_invoice_metadata.get('invoiceNumber'),
        #         "payment_date": instance.date_modified
        #     }

        #     send_payment_receipt_email.apply_async(args=[client_record.id, client_record.email, email_placeholders])

        # except Exception as e:
        #     print(f"Error in sending Paymnet receipt email:{e}")

def after_commit_listener(session, flush_context):
    try:
        created_instances = list(session.new)
        updated_instances = list(session.dirty)

        for instance in created_instances:
            if isinstance(instance, PbInvoice):
                handle_created_invoice(instance)

        for instance in updated_instances:
            if isinstance(instance, PbInvoice):
                handle_updated_invoice(instance)
    except Exception as e:
        print(f"Error in after_commit_listener: {e}")

event.listen(Session, 'after_flush', after_commit_listener)
