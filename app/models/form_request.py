import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Boolean, or_
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
from sqlalchemy.orm import relationship
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import event
from sqlalchemy.orm import object_mapper

from ..database import db
from app.models import ClientRecord
from .pb_session import PbSession
from .pb_package import PbPackage
from .package import DISCOUNTS, Package
from sqlalchemy import desc

from app.helpers.medication_dose_helper import (
    HALLANDALE_DOSES_DICT,
    BOOTHWYN_DOSES_DICT,
    STATE_PHARMACY,
    STATE_PHARMACY_OLD,
    VIOS_DOSES_DICT,
    RED_ROCK_DOSES_DICT,
    ABSOLUTE_RX_DOSES_DICT,
    HALLANDALE_DOSES_DICT_E,
    NO_PHARMACY,
    HALLANDALE_STATES
)


class FormRequest(db.Model):
    __tablename__ = 'form_requests'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    client_record_id = Column(String(24), ForeignKey('client_record.id'), nullable=False)
    form_request_id = Column(String(), unique=True, nullable=False)
    form_id = Column(String(), nullable=False)
    form_request_data = Column(JSONB, nullable=False)
    discount_dict = Column(JSONB, nullable=False)
    ic_hpi = Column(Text(), nullable=True)
    ic_pmh = Column(Text(), nullable=True)
    ic_assessment_and_plan = Column(Text(), nullable=True)
    message_to_patient = Column(Text(), nullable=True)
    prescription_notes = Column(Text(), nullable=True)
    task_message = Column(Text(), nullable=True)
    contraindications = Column(Text(), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    reviewed_at = Column(DateTime, nullable=True)

    send_review = Column(Boolean(), nullable=True, default=False)
    submit = Column(Boolean(), nullable=True, default=False)
    medication = Column(String(200), nullable=True)
    dose = Column(String(200), nullable=True)
    zepbound_dose = Column(String(200), nullable=True)
    wegovy_dose = Column(String(200), nullable=True)
    preferred_dose = Column(String(200), nullable=True)
    current_medication = Column(String(300), nullable=True)
    weight = Column(String(), nullable=True)
    preferred_medications = Column(String(200), nullable=True)
    preferred_plan = Column(String(200), nullable=True)
    discount = Column(String(300), nullable=True)
    goals = Column(String(300), nullable=True)
    service = Column(String(200), nullable=True)
    completed = Column(Boolean(), nullable=True)
    notification_consent = Column(Boolean(), nullable=False, default=False)
    status = Column(String(50), nullable=True, default="Pending")
    ai_processed = Column(Boolean(), nullable=True, default=False)
    trustpilot_status = Column(String(200), nullable=True, default='Pending')
    user_id = Column(UUID(as_uuid=True), ForeignKey('user.id'), nullable=True)
    package_id = Column(UUID(as_uuid=True), ForeignKey('packages.id'), nullable=True)
    # pb_session_id = Column(UUID(as_uuid=True), ForeignKey('pb_sessions.id'), nullable=True)
    session_id = Column(UUID(as_uuid=True), nullable=True)
    has_sessions = Column(Boolean(), default=False)
    has_package = Column(Boolean(), default=False)
    has_pp = Column(Boolean(), default=False)
    has_session_note = Column(Boolean(), default=False)
    has_order = Column(Boolean(), default=False)
    has_order_note = Column(Boolean(), default=False)
    session_note_id = Column(String(32), nullable=True)
    order_note_id = Column(String(32), nullable=True)
    has_order_temp = Column(Boolean(), nullable=True)
    promo_code = Column(String(200), nullable=True)
    starter_pack = Column(Boolean(), default=False)
    session_note_sms_send = Column(Boolean(), nullable=True)
    skip_description = Column(String(200), nullable=True)
    insurance = Column(Boolean(), nullable=False, default=False)

    reviewed_by_user_id = Column(UUID(as_uuid=True), ForeignKey('user.id'), nullable=True)
    reviewed_by_user = relationship('User', back_populates='ic_reviewed_by', foreign_keys=[reviewed_by_user_id])


    client_record = relationship("ClientRecord", back_populates="form_requests")
    user = relationship("User", back_populates="form_requests", foreign_keys=[user_id])
    order = relationship('Order', back_populates='form_request', uselist=False)
    package = relationship("Package", back_populates="form_request", uselist=False)
    pb_invoice = relationship("PbInvoice", back_populates="form_request", uselist=False)
    pb_session = relationship("PbSession", back_populates="form_request")

    def __init__(self, client_record_id, form_request_id, form_id, form_request_data, completed_at, created_at, service, completed, user_id):
        self.client_record_id = client_record_id
        self.form_request_id = form_request_id
        self.form_id = form_id
        self.form_request_data = form_request_data
        self.completed_at = completed_at
        self.created_at = created_at
        self.service = service
        self.completed = completed
        self.user_id = user_id

    def to_dict(self):
        return {
            'invoice_status': self.pb_invoice.status if self.pb_invoice else None,
            'id': str(self.id),
            'name': f"{self.client_record.first_name} {self.client_record.last_name}",
            'email': self.client_record.email,
            'verification_status': self.client_record.is_verified(),
            'service': self.service,
            'client_record_id': self.client_record_id,
            'form_request_id': self.form_request_id,
            'form_id': self.form_id,
            'form_name': PR_FORMS.get(self.form_id, {}).get('original_name'),
            'form_pb_link': f"https://my.practicebetter.io/#/p/clients/{self.client_record_id}/forms/{self.form_request_id}",
            'ic_hpi': self.ic_hpi,
            'ic_pmh': self.ic_pmh,
            'zepbound_dose': self.zepbound_dose,
            'wegovy_dose': self.wegovy_dose,
            'ic_assessment_and_plan': self.ic_assessment_and_plan,
            'prescription_notes': self.prescription_notes,
            'created_at': self.created_at.strftime("%m/%d/%Y %H:%M:%S"),
            'completed_at': self.completed_at.strftime("%m/%d/%Y %H:%M:%S") if self.completed_at else None,
            'completed': self.completed,
            'updated_at': self.updated_at.strftime("%m/%d/%Y %H:%M:%S"),
            # 'send_review': self.send_review,
            'submit': self.submit,
            'notification_consent': self.notification_consent,
            'medication': self.medication,
            'dose': self.dose,
            'weight': self.weight,
            'preferred_medications': self.preferred_medications,
            'preferred_plan': self.preferred_plan,
            'status': self.status,
            'message_to_patient': self.message_to_patient,
            'ai_processed': self.ai_processed,
            'task_message': self.task_message,
            'consultant': get_consultant_name(self),
            'reviewed_by': get_reviewer_name(self),
            'consultant_id': self.user_id,
            'pb_consultant_id': self.user.pb_consultant_id,
            'discount': self.discount,
            'goals': self.goals,
            'contraindications': self.contraindications,
            'session_note_id': self.session_note_id,
            'order_note_id': self.order_note_id,
            'trustpilot_status': self.trustpilot_status,
            'package': self.package.to_dict() if self.package else None,
            'reviewed_at': self.reviewed_at.strftime("%m/%d/%Y %H:%M:%S") if self.reviewed_at else 'N/A',
            'pb_invoice': self.pb_invoice.to_dict() if self.pb_invoice else None,
            'state': self.client_record.profile.get("address", {}).get("region", ""),
            'send_to_pharmacy': self.order.added_to_sheet if self.order else None,
            'session_note_sms_send': self.session_note_sms_send,
            'promo_code': self.promo_code,
            'discount_dict': self.discount_dict,
            'starter_pack': self.starter_pack,
            'order_date': self.order.order_date if self.order else None,
            'skip_description': self.skip_description,
            'insurance': self.insurance
        }

    def to_report(self):
        return {
            'id': str(self.id),
            'name': f"{self.client_record.first_name} {self.client_record.last_name}",
            'email': self.client_record.email,
            'client_record_id': self.client_record_id,
            'form_request_id': self.form_request_id,
            'invoice':   True if self.pb_invoice else False,
            'invoice_paid': self.invoice_status,
            'invoice_paid_at': self.pb_invoice.date_modified if self.pb_invoice else None,
            'is_reviewed': self.is_reviewed,
            'has_sessions': self.has_sessions,
            'has_package': self.has_package,
            'has_pp': self.has_pp,
            'consultant': get_consultant_name(self),
            'has_order': self.has_order,
            'has_session_note': self.has_session_note,
            'has_order_note': self.has_order_note,
            'ai_processed': self.ai_processed,
            'completed': self.completed,
            'package_name': self.package.pb_package.name if self.package else None,
            'order_tracking_number': self.order.tracking_number if self.order else None,
            'order_status': self.order.ups_status if self.order else None,
            'created_at': self.created_at.strftime("%m/%d/%Y %H:%M:%S"),
            'reviewed_at': self.reviewed_at.strftime("%m/%d/%Y %H:%M:%S") if self.reviewed_at else 'N/A',
            'completed_at': self.completed_at.strftime("%m/%d/%Y") if self.completed_at else 'N/A',
        }

    @property
    def package_name(self):
        try:
            return self.package.pb_package.name
        except AttributeError:
            return None

    @property
    def invoice_status(self):
        try:
            if self.pb_invoice and self.pb_invoice.status == 'paid':
                return True
            else:
                return False
        except AttributeError:
            return None

    @property
    def is_reviewed(self):
        try:
            return (self.status == "Reviewed")
        except AttributeError:
            return None

    @staticmethod
    def find_or_create(data):
        from app.models import User
        # from app.workers.email_workers import send_acknowledgement_and_guidance_email
        try:
            form_request = FormRequest.query.filter_by(form_request_id=data['id']).first()
            if form_request:
                client_record_id = data.get('clientRecord', '').get('id', '')
                form_id = data.get('form', '').get('id', '')
                started = data.get('started')
                completed = data.get('completed')
                if completed:
                    client_record = ClientRecord.query.get(client_record_id)
                    form_request.form_request_data = data
                    form_request.completed_at = data.get('dateCompleted')
                    form_request.completed = completed
                    form_request.service=get_service(client_record.related_tags)
                    db.session.commit()
                    print(f"Form updated --> {form_request.id}")
                    return form_request
                else:
                    print("Will update form when completed by client")
            else:
                client_record_id = data.get('clientRecord', '').get('id', '')
                client_record = ClientRecord.query.get(client_record_id)
                consultant_id = data.get("consultant").get("id")
                user = User.query.filter_by(pb_consultant_id=consultant_id).first()
                user_id = user.id if user else ''

                if not client_record:
                    from app.services import get_client
                    client_record = get_client(client_record_id)

                form_id = data.get('form', '').get('id', '')
                started = data.get('started')
                completed = data.get('completed', False)

                form_request = FormRequest(
                    client_record_id=client_record.id,
                    form_request_id=data.get('id'),
                    form_id=form_id,
                    form_request_data=data,
                    completed_at=data.get('dateCompleted'),
                    created_at=data.get('dateCreated'),
                    service=get_service(client_record.related_tags),
                    completed=completed,
                    user_id=user_id
                )
                db.session.add(form_request)
                db.session.commit()

                # try:
                #     send_acknowledgement_and_guidance_email.apply_async(
                #         args=[
                #             client_record.id,
                #             client_record.email,
                #             {"first_name": client_record.first_name},
                #         ]
                #     )
                
                # except Exception as e:
                #     print(f"Error in sending Welcome email: {e}")

                return form_request
        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Error: {e}")
            return None


def after_form_request_update(mapper, connection, target):
    from app.workers import send_trustpilot_review_worker_ic, update_ic_sheet_worker, send_sesssion_note_ic_sms_worker, send_dose_discrepancy_email
    session = db.session.object_session(target)
    state = db.inspect(target)

    if (
        state.attrs.discount.history.has_changes() or
        state.attrs.preferred_plan.history.has_changes() or
        state.attrs.medication.history.has_changes() or
        state.attrs.starter_pack.history.has_changes()
    ):
        # discount_history = state.attrs.discount.history
        # old_discount = discount_history.deleted[0] if discount_history.deleted else None
        # new_discount = discount_history.added[0] if discount_history.added else None

        # plan_history = state.attrs.preferred_plan.history
        # old_plan = plan_history.deleted[0] if plan_history.deleted else None
        # new_plan = plan_history.added[0] if plan_history.added else None

        # medication_history = state.attrs.medication.history
        # old_medication = medication_history.deleted[0] if medication_history.deleted else None
        # new_medication = medication_history.added[0] if medication_history.added else None

        # print(f"Discount changed from {old_discount} to {new_discount}")
        # print(f"Preferred plan changed from {old_plan} to {new_plan}")
        # print(f"Medication changed from {old_medication} to {new_medication}")

        try:
            package_id = get_selected_package(target)
            print("package_id", package_id)
            if package_id:
                update_data = {'package_id': package_id}
            else:
                update_data = {'package_id': None}
            session.query(FormRequest).filter_by(id=target.id).update(update_data)
        except SQLAlchemyError as e:
            session.rollback()
            print(f"Error during update callback: {e}")

    if (state.attrs.status.history.has_changes()
        and target.status == "Reviewed"
        and target.trustpilot_status not in ["Pending", "Sent"]
    ):
        try:
            send_trustpilot_review_worker_ic.apply_async(args=[target.id])
        except Exception as e:
            print(f"Error triggering SMS worker: {e}")

    if state.attrs.status.history.has_changes():

        if target.status in ["Reviewed", "Follow-up"]:
            FormRequest.query.filter(FormRequest.id == target.id).update({
                "reviewed_at": datetime.now()
            })

        if target.status == 'Reviewed':
            try:
                print(target.session_note_id)
                print(target.session_note_id)
                print(target.session_note_id)
                print(target.session_note_id)
                send_sesssion_note_ic_sms_worker.apply_async(args=[target.id])
            except Exception as e:
                print(f"Error sending session note link sms via twilio: {e}")

            try:
                update_ic_sheet_worker.apply_async(args=[target.id, "Submitted", ''])
            except Exception as e:
                print(f"Error Updating check sheet: {e}")
            # try:
            #     if target.preferred_medications == target.medication:
            #         progression = DOSE_PROGRESSION.get(target.medication, [])
            #         prev_dose = target.preferred_dose
            #         new_dose = target.dose
            #         if prev_dose and new_dose:
            #             prev_index = progression.index(prev_dose)
            #             new_index = progression.index(new_dose)
            #             if new_index - prev_index > 1:
            #                 try:
            #                     client_record = target.client_record
            #                     email_placeholders = {
            #                         "email": client_record.email}
            #                     send_dose_discrepancy_email.apply_async(args=[client_record.id, email_placeholders])
            #                 except Exception as e:
            #                     print(f"Error triggering email: {e}")
            # except Exception as e:
            #     print(f"Error triggering email: {e}")

def after_create_form_request(mapper, connection, target):
    from app.workers import update_ic_sheet_worker
    session = db.session.object_session(target)
    state = db.inspect(target)
    try:
       update_ic_sheet_worker.apply_async(args=[target.id, "Initial consultation prepared (only for IC)", ''])
    except Exception as e:
        session.rollback()
        print(f"Error : {e}")

event.listen(FormRequest, 'after_update', after_form_request_update)
event.listen(FormRequest, 'after_insert', after_create_form_request)

def get_selected_package(form_request):
    from app.helpers.medication_dose_helper import STATE_PHARMACY, STATE_PHARMACY_OLD
    profile = form_request.client_record.profile if form_request.client_record else {}
    state = profile.get("address", {}).get("region") if "address" in profile else ""
    starter_pack = form_request.starter_pack
    form_id = form_request.form_id
    query = Package.query.filter(
        Package.is_active == True,
        Package.plan == form_request.preferred_plan,
        Package.medication == form_request.medication,
        Package.insurance == form_request.insurance,
        or_(Package.discount == '', Package.discount.is_(None))
    )

    if form_id in ['67d135d17568c354bc68b70d', '67d4844488106d5b16fdb991', '67dde1c47928baa677c166b7']:
        query = query.filter(Package.invoice_amount.isnot(None), Package.invoice_amount != 0)
    else:
        if starter_pack:
            if state in STATE_PHARMACY["Hallandale"]:
                query = query.filter(Package.invoice_amount_starter.isnot(None), Package.invoice_amount_starter != 0)
            elif state in STATE_PHARMACY['Boothwyn']:
                query = query.filter(Package.invoice_amount_starter_boothwyn.isnot(None), Package.invoice_amount_starter_boothwyn != 0)
            elif state in STATE_PHARMACY['AbsoluteRx']:
                query = query.filter(Package.invoice_amount_starter_boothwyn.isnot(None), Package.invoice_amount_starter_boothwyn != 0)
        else:
            if state in STATE_PHARMACY["Hallandale"]:
                query = query.filter(Package.invoice_amount.isnot(None), Package.invoice_amount != 0)
            elif state in STATE_PHARMACY['Boothwyn']:
                query = query.filter(Package.invoice_amount_boothwyn.isnot(None), Package.invoice_amount_boothwyn != 0)
            elif state in STATE_PHARMACY['AbsoluteRx']:
                query = query.filter(Package.invoice_amount_boothwyn.isnot(None), Package.invoice_amount_boothwyn != 0)
    selected_package = query.first()
    return selected_package.id if selected_package else None


def get_consultant_name(self):
    consultant = self.user
    return f"{consultant.first_name} {consultant.last_name}"

def get_reviewer_name(self):
    consultant = self.reviewed_by_user
    if consultant:
        return f"{consultant.first_name} {consultant.last_name}"
    else:
        return "N/A"

def get_service(tag_ids):
    services = {
        '657f6111079425c248e41891': 'WT Loss - Self Pay',
        '657f60ec079425c248e3c371': 'WT Loss - Insurance'
    }
    for tag_id in tag_ids:
        if tag_id in services:
            return services[tag_id]
    return 'N/A'


def get_pharmacy_and_dose_dict(form_request):
    profile = getattr(getattr(form_request, "client_record", None), "profile", {}) or {}
    region = profile.get("address", {}).get("region", "") or ""
    form_id = form_request.form_id
    medication = form_request.medication

    if (
        medication.lower() == "semaglutide"
        and form_request.preferred_plan == "9 month"
        and region in HALLANDALE_STATES
    ):
        if form_request.goals == "Escalation":
            return "Hallandale", HALLANDALE_DOSES_DICT_E, True
        elif form_request.goals == "Maintenance":
            return "Hallandale", HALLANDALE_DOSES_DICT, False

    if (
        medication in [
            "Semaglutide",
            "Semaglutide-Methylcobalamin",
            "Semaglutide-methylcobalamin",
            "Tirzepatide-Methylcobalamin",
            "Tirzepatide-methylcobalamin"
        ]
        and (region not in ["VA", "AL"])
    ):
        return "AbsoluteRx", ABSOLUTE_RX_DOSES_DICT, False

    if region in STATE_PHARMACY['Hallandale']:
        pharmacy_name = "Hallandale"
    elif region in STATE_PHARMACY['Boothwyn']:
        pharmacy_name = "Boothwyn"
    elif region in STATE_PHARMACY['AbsoluteRx']:
        pharmacy_name = "AbsoluteRx"
    else:
        pharmacy_name = "No Pharmacy"

    DOSE_DICT_MAPPING = {
        'Hallandale': HALLANDALE_DOSES_DICT,
        'Boothwyn': BOOTHWYN_DOSES_DICT,
        'AbsoluteRx': ABSOLUTE_RX_DOSES_DICT,
        'No Pharmacy': NO_PHARMACY
    }

    if pharmacy_name in ["Hallandale", "AbsoluteRx"] and medication.lower() == "liraglutide":
        return "Hallandale", HALLANDALE_DOSES_DICT, False
    elif form_request.goals == "Escalation" and pharmacy_name == "Hallandale" and medication.lower() == "liraglutide":
        return "Hallandale", HALLANDALE_DOSES_DICT, False
    elif form_request.goals == "Escalation" and pharmacy_name == "Hallandale" and form_request.package and form_request.package.plan != "Month to month":
        dose_dict = HALLANDALE_DOSES_DICT_E
        return pharmacy_name, dose_dict, True
    elif form_id == "67d4844488106d5b16fdb991":
        return "Hallandale", HALLANDALE_DOSES_DICT, False
    elif form_request.medication.lower() == "zepbound":
        # dose_dict = DOSE_DICT_MAPPING.get("Boothwyn")
        dose_dict = BOOTHWYN_DOSES_DICT
        return "Lilly Direct", dose_dict, False
    elif form_request.medication.lower() == "wegovy":
        # dose_dict = DOSE_DICT_MAPPING.get("Boothwyn")
        dose_dict = BOOTHWYN_DOSES_DICT
        return "Novocare", dose_dict, False
    else:
        dose_dict = DOSE_DICT_MAPPING.get(pharmacy_name)
        return pharmacy_name, dose_dict, False
    return None, None, None

def calculate_ic_package_amount(form_request):
    from app.helpers.medication_dose_helper import STATE_PHARMACY, STATE_PHARMACY_OLD
    profile = getattr(getattr(form_request, 'client_record', None), 'profile', {}) or {}
    region = profile.get('address', {}).get('region', '')
    package = form_request.package
    form_id = form_request.form_id

    if not package:
        return 0, 0

    if form_request.medication.lower() == "zepbound":
        return 9900, 99

    if form_request.starter_pack:
        amount_fields = {
            'Hallandale': 'invoice_amount_starter',
            'Red Rock': 'invoice_amount_starter_redrock',
            'Vios': 'invoice_amount_starter_vios',
            'Boothwyn': 'invoice_amount_starter_boothwyn',
            'AbsoluteRx': 'invoice_amount_starter_boothwyn'
        }
    else:
        amount_fields = {
            'Hallandale': 'invoice_amount',
            'Red Rock': 'invoice_amount_redrock',
            'Vios': 'invoice_amount_vios',
            'Boothwyn': 'invoice_amount_boothwyn',
            'AbsoluteRx': 'invoice_amount_boothwyn'
        }

    if form_id in ['67d135d17568c354bc68b70d', '67d4844488106d5b16fdb991', '67dde1c47928baa677c166b7']:
        field = 'invoice_amount'
    elif form_id in ['67908a36ba70b4b946737d00', '67d138817568c354bc68be83', '67d139407568c354bc68c1b0', '6463f6478b54b82d2bff1bae', '685c7074e5286050cb4c6abf']:
        pharmacy_dict = STATE_PHARMACY
        if region in pharmacy_dict["Hallandale"]:
            field = amount_fields['Hallandale']
        elif region in pharmacy_dict["Boothwyn"]:
            field = amount_fields['Boothwyn']
        elif region in pharmacy_dict["AbsoluteRx"]:
            field = amount_fields['AbsoluteRx']
        else:
            return 0, 0
    else:
        pharmacy_dict = STATE_PHARMACY_OLD
        if region in pharmacy_dict["Hallandale"]:
            field = amount_fields['Hallandale']
        elif region in pharmacy_dict["Red Rock"]:
            field = amount_fields['Red Rock']
        elif region in pharmacy_dict["Vios"]:
            field = amount_fields['Vios']
        else:
            return 0, 0
    email_amount = getattr(package, field)
    if email_amount and isinstance(email_amount, (int, float)):
        amount = email_amount * 100
        return amount, email_amount
    return 0, 0

DOSE_PROGRESSION = {
    "Tirzepatide": ["2.5", "5", "7.5", "10", "12.5", "15"],
    "Semaglutide": ["0.25", "0.5", "1", "1.7", "2.4"],
}

PR_FORMS = {
    "V2": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "V2 INTAKE FORM"
    },
    "685c7074e5286050cb4c6abf": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Getting Started: Initial Consultation - Semaglutide - AR, CA, KS, MI, MN, MS, MA, NM, NJ, WA, OR"
    },
    "682cc9b0296113b2f41ea42b": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Getting Started: Initial Consultation - Liraglutide"
    },
    "6729169fd97dc2e0e3624318": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Getting Started: Initial Consultation Form"
    },
    "67dde1c47928baa677c166b7": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Getting Started: Initial Consultation - Wegovy"
    },
    "67d4844488106d5b16fdb991": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Metabolic Health: Initial Consultation to find a tailored plan, just for you"
    },
    "678ed1c9476f31444fb9b9b6": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Getting Started: Initial Consultation - Semaglutide"
    },
    "67908a36ba70b4b946737d00": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Getting Started: Initial Consultation - Tirzepatide"
    },
    "678a087f8639ad4f5c852292": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Getting Started: Initial Consultation Form - Semaglutide - AR, KS, MI, MN, MS"
    },
    "67901483b91d415245e2be6c": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Getting Started: Initial Consultation Form - Tirzepatide - AR, KS, MI, MN, MS"
    },
    "678a07358639ad4f5c851fc4": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Getting Started: Initial Consultation Form - Semaglutide - CA"
    },
    "67901066b91d415245e277f0": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Getting Started: Initial Consultation Form - Tirzepatide - CA"
    },
    "67d138817568c354bc68be83": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Getting Started: Initial Consultation Form - Semaglutide - AL, AR, CA, KS, MI, MN, MS"
    },
    "67d139407568c354bc68c1b0": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Getting Started: Initial Consultation Form - Tirzepatide - AL, AR, CA, KS, MI, MN, MS"
    },
    "6463f6478b54b82d2bff1bae": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Weight Loss Program Intake Form - Insurance"
    },
    "67d135d17568c354bc68b70d": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Getting Started: Initial Consultation - Zepbound"
    },
    "6517100f59761126ff10ba53": {
        "ai_prompt": [
            {"prompt": "VF - Interval History", "column": "vf_interval_history"},
            {"prompt": "VF - Message to patient", "column": "message_to_patient"}
        ],
        "original_name": "Online Monthly Questionnaire"
    },
    "682778c49619e0b1d92cd376": {
        "ai_prompt": [
            {"prompt": "VF - Interval History", "column": "vf_interval_history"},
            {"prompt": "VF - Message to patient", "column": "message_to_patient"}
        ],
        "original_name": "Peptide - Online Monthly Questionnaire"
    }
}

PLANS_DICT = {
    "2-Month Starter Pack ($299/mo): Total of $598 for two vials (2.5 mg & 5 mg), for those new to GLP-1 medications.": "2 month",
    "2-Month Package ($399/mo): Total of $798 billed once, two vials shipped together.": "2 month",
    "2-Month Starter Pack ($199/mo): $398 for two vials (0.25 mg & 0.5 mg), for those new to GLP-1 medications.": "2 month",
    "2-Month Package ($249/mo): Total of $498 billed once, two vials shipped together.": "2 month",
    "Starter Package: For first-time GLP-1 patients. $199/month. Total billed once: $597 for 3 months. Three vials are sent at the same time.": "3 month",
    "6-month package. $299/mo. Total billed once: $1974 for 9 months. Six vials are sent at the same time.": "6 month",
    "3-month package. $329/mo. Total billed once: $987 for 3 months. Three vials are sent at the same time.": "3 month",
    "Monthly subscription, $349/mo": "Month to month",
    "2-Month Starter Pack ($179/mo): $358 for two vials (0.25 mg & 0.5 mg), for those new to GLP-1 medications.": "2 month",
    "2-Month Package ($199/mo); Total of $398 billed once, two vials shipped together.": "2 month",
    "Monthly subscription, $249/mo": "Month to month",
    "Monthly subscription ($249/mo)": "Month to month",
    "2-Month Package ($249/mo), $498 billed once, two vials shipped together.": "2 month",
    "2-Month Starter Pack ($199/mo): $398 billed once, two vials (0.25 mg & 0.5 mg), for those new to GLP-1": "2 month",
    "3-Month Starter Pack ($279/mo): $837 for three vials (2.5 mg, 5 mg & 7.5 mg), for those new to GLP-1 medications.": "3 month",
    "6-month-package ($299/mo): Total of $1794 billed once, six vials shipped together.": "6 month",
    "9-month package. ($299/mo). Total of $2691 billed once, nine vials are sent at the same time.": "9 month",
    "3-Month Package ($329/mo): Total of $987 billed once, three vials shipped together.": "3 month",
    "Monthly subscription, $249/mo": "Month to month",
    "3-Month Package ($199/mo): Total of $597 billed once, three vials shipped together.": "3 month",
    "6-month-package ($179/mo): Total of $1074 billed once, six vials shipped together.": "6 month",
    "3-Month Starter Pack ($159/mo): $477 for three vials (0.25 mg, 0.5 mg & 1 mg), for those new to GLP-1 medications.": "3 month",
    "2-Month Starter Pack ($279/mo): $558 for two vials (0.25 mg & 0.5 mg), for those new to GLP-1 medications.": "2 month",
    "2-Month Package ($329/mo); Total of $658 billed once, two vials shipped together.": "2 month",
    "Month to month (Most flexible).": "Month to month",
    "Month to month (Most flexible). Not available for Tirzepatide": "Month to month",
    "2 month-package (CA, KS, MN). Paid upfront. Save 10%. $398 for Semaglutide, $598 for Tirzepatide": "2 month",
    "3 month-package (All states except AL, AR, CA, KS, MI, MN, MS). Paid upfront. Save 10%. $597 for Semaglutide, $987 for Tirzepatide": "3 month",
    "3 month-package (All states except AL, AR, CA, KS, MI, MN, MS). Save 10%. Paid upfront. $597 for Semaglutide, $987 for Tirzepatide": "3 month",
    "3 months. Paid upfront. Save 10%. $597 for Semaglutide, $987 for Tirzepatide": "3 month",
    "6 month-package (All states except AL, AR, CA, KS, MI, MN, MS). Paid upfront. Save 15%. $1074 for Semaglutide, $1794 for Tirzepatide": "6 month",
    "6 month-package (All states except AL, AR, CA, KS, MI, MN, MS). Paid upfront. Save 10%. $1074 for Semaglutide, $1794 for Tirzepatide": "6 month",
    "6 months. Paid upfront. Save 15%. $1074 for Semaglutide, $1794 for Tirzepatide": "6 month",
    "9 months. Paid upfront. Save 15%. $1611 for Semaglutide, $2691 for Tirzepatide": "9 month",
    "Monthly subscription. Semaglutide: $249/mo; Tirzepatide: $349/mo": "Month to month",
    "2-month package. Save 15-20%. Semaglutide: $398/2mo; Tirzepatide: $658/2mo. Paid upfront.": "2 month",
    "CA- Monthly subscription. Semaglutide : $249/mo, Tirzepatide: $399/mo": "Month to month",
    "CA- 2 month-package. Paid upfront: Semaglutide : $498/2mo, Tirzepatide: $798/2mo": "2 month",
    "3 month-package (All states except AL, AR, CA, KS, MI, MN, MS). Paid upfront. $597 for Semaglutide, $987 for Tirzepatide":"3 month",
    "6 month-package (All states except AL, AR, CA, KS, MI, MN, MS). Paid upfront. $1074 for Semaglutide, $1794 for Tirzepatide": "6 month",
    "2 month-package (CA, KS, MN, AR, MI, MN, MS). Save 10%. $398 for Semaglutide, $598 for Tirzepatide": "2 month",
    "2-month Starter Package. Semaglutide: $198/2mo; Tirzepatide: $398/2mo. Paid upfront.": "2 month",
    "3 month-package . Paid upfront. $597 for Semaglutide, $987 for Tirzepatide": "3 month",
    "6 month-package . Paid upfront. $1074 for Semaglutide, $1794 for Tirzepatide": "6 month",
    "3 month starter package. Semaglutide $297/ 3 mo. Tirzepatide $597/ 3 mo. For patients new to GLP-1 medications": "3 month",
    "2-Month Package ($329/mo); Total of $658 billed once, two vials shipped together.": "2 month",
    "2-Month Starter Pack ($279/mo): $558 for two vials (2.5 mg & 5 mg), for those new to GLP-1 medications.": "2 month",
    "6-month-package ($199/mo): Total of $1194 billed once, six vials shipped together.": "6 month",
    "9-month-package ($179/mo): Total of $1611 billed once, nine vials shipped together.": "9 month"
}
