import uuid
import json
from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
from sqlalchemy.dialects import postgresql
from dateutil.relativedelta import relativedelta
from sqlalchemy.orm import relationship
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import event
from sqlalchemy.orm import object_mapper
from sqlalchemy.orm.attributes import flag_modified
from typing import Optional

from ..database import db
from app.models import ClientRecord
from .pb_session import PbSession
from .pb_package import PbPackage
from .package import DISCOUNTS, Package
from sqlalchemy import desc


class VirtualFollowUp(db.Model):
    __tablename__ = 'virtual_follow_ups'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    client_record_id = Column(String(24), ForeignKey('client_record.id'), nullable=False)
    form_request_id = Column(String(), unique=True, nullable=True)
    form_id = Column(String(), nullable=True)
    form_request_data = Column(JSONB, nullable=True)
    vf_interval_history = Column(Text(), nullable=True)
    vf_weight_loss_history = Column(Text(), nullable=True)
    message_to_patient = Column(Text(), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    send_review = Column(Boolean(), nullable=True, default=False)
    submit = Column(Boolean(), nullable=True, default=False)
    medication = Column(String(200), nullable=True)
    dose = Column(String(200), nullable=True)
    weight = Column(String(), nullable=True)
    satisfaction = Column(String(), nullable=True)
    appetite_suppression = Column(String(50), nullable=True)
    side_effects = Column(String(), nullable=True)
    preferred_plan = Column(String(200), nullable=True)
    goals = Column(String(300), nullable=True)
    service = Column(String(200), nullable=True)
    completed = Column(Boolean(), nullable=True)
    order_placed = Column(Boolean(), nullable=True, default=False)
    status = Column(String(50), nullable=True, default="Pending")
    ai_processed = Column(Boolean(), nullable=True, default=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey('user.id'), nullable=True)
    package_id = Column(UUID(as_uuid=True), ForeignKey('packages.id'), nullable=True)
    # pb_session_id = Column(UUID(as_uuid=True), ForeignKey('pb_sessions.id'), nullable=True)
    session_id = Column(UUID(as_uuid=True), nullable=True)

    plan_name = Column(String(300), nullable=True)
    next_invoice_amount = Column(Integer(), nullable=True)
    next_payment_date = Column(DateTime(), nullable=False)
    order_date = Column(DateTime(), nullable=True)
    reviewed_at = Column(DateTime(), nullable=True)
    reviewed_by_user_id = Column(UUID(as_uuid=True), ForeignKey('user.id'), nullable=True)
    reviewed_by_user = relationship('User', back_populates='followup_reviewed_by', foreign_keys=[reviewed_by_user_id])

    new_medication = Column(String(300), nullable=True)
    new_dose = Column(String(300), nullable=True)
    new_plan = Column(String(500), nullable=True)
    new_goals = Column(String(300), nullable=True)
    session_note_id = Column(String(32), nullable=True)
    order_note_id = Column(String(32), nullable=True)
    has_session_note = Column(Boolean(), default=False)
    discontinue_medication = Column(Boolean(), default=False)
    combo_medication = Column(String(200), nullable=True)
    switch_to_combo_medication = Column(Boolean(), default=False)

    trustpilot_status = Column(String(200), nullable=True, default='Pending')
    order_placed_temp = Column(Boolean(), nullable=True)

    form_created_sms_sent = Column(Boolean(), nullable=False, default=False)
    form_created_sms_sent_at = Column(DateTime(), nullable=True)
    form_reminder_sms_sent = Column(Boolean(), nullable=False, default=False)
    form_reminder_sms_sent_at = Column(DateTime(), nullable=True)

    client_record = relationship("ClientRecord", back_populates="virtual_follow_ups")
    user = relationship("User", back_populates="virtual_follow_ups", foreign_keys=[user_id])
    package = relationship("Package", back_populates="virtual_follow_up", uselist=False)
    pb_invoice = relationship("PbInvoice", back_populates="virtual_follow_up", uselist=False)
    pb_session = relationship("PbSession", back_populates="virtual_follow_up", uselist=False)

    def __init__(self, client_record_id, user_id, form_request_id=None, form_id=None, form_request_data=None, completed_at=None, created_at=None, service=None, completed=False):
        self.client_record_id = client_record_id
        self.user_id = user_id
        self.form_request_id = form_request_id
        self.form_id = form_id
        self.form_request_data = form_request_data
        self.completed_at = completed_at
        self.created_at = created_at
        self.service = service
        self.completed = completed

    def get_medication(self) -> Optional[str]:
        if self.switch_to_combo_medication and self.combo_medication:
            return self.combo_medication
        elif self.new_medication:
            return self.new_medication
        return self.medication

    def to_dict(self):
        profile = self.client_record.profile if self.client_record.profile else {}
        state = profile.get("address", {}).get("region") if "address" in profile else ""
        return {
            'no_order_required': self.pb_session.no_order_required if self.pb_session else None,
            'combo_medication': self.combo_medication,
            'id': str(self.id),
            'name': f"{self.client_record.first_name} {self.client_record.last_name}",
            'email': self.client_record.email,
            'state': state,
            'service': self.service,
            'client_record_id': self.client_record_id,
            'form_request_id': self.form_request_id,
            'form_id': self.form_id,
            'form_name': PR_FORMS.get(self.form_id, None).get('original_name') if self.form_id else None,
            'form_pb_link': f"https://my.practicebetter.io/#/p/clients/{self.client_record_id}/forms/{self.form_request_id}",
            'vf_interval_history': self.vf_interval_history,
            'vf_weight_loss_history': self.vf_weight_loss_history,
            'created_at': self.created_at.strftime("%m/%d/%Y %H:%M:%S"),
            'completed_at': self.completed_at.strftime("%m/%d/%Y %H:%M:%S") if self.completed_at else None,
            'completed': self.completed,
            'updated_at': self.updated_at.strftime("%m/%d/%Y %H:%M:%S"),
            # 'send_review': self.send_review,
            'submit': self.submit,
            'medication': self.medication,
            'dose': self.dose,
            'weight': self.weight,
            'weight_trends': self.weight_trends,
            'satisfaction': self.satisfaction,
            'appetite_suppression': self.appetite_suppression,
            'side_effects': self.side_effects,
            'status': self.status,
            'order_date': self.order_date,
            'message_to_patient': self.message_to_patient,
            'ai_processed': self.ai_processed,
            'consultant': get_consultant_name(self),
            'reviewed_by': get_reviewer_name(self),
            'consultant_id': self.user_id,
            'pb_consultant_id': self.user.pb_consultant_id,
            'goals': self.goals,
            'package': self.package.to_dict() if self.package else None,
            # 'pb_session': self.pb_session.to_dict() if self.pb_session else None,
            'session_date': self.pb_session.session_date.strftime("%m/%d/%Y") if self.pb_session else None,
            'pb_session': self.pb_session.session_date if self.pb_session else None,
            'last_order_date': last_order_date(self.client_record),
            'plan_name': self.plan_name,
            'next_invoice_amount': int(self.next_invoice_amount)/100 if self.next_invoice_amount else 'N/A',
            'next_payment_date': self.next_payment_date,
            'pb_invoice': getattr(self.pb_session, 'pb_invoice', None) and getattr(self.pb_session.pb_invoice, 'to_dict', lambda: None)(),
            'new_medication': self.new_medication,
            'new_dose': self.new_dose,
            'new_plan': self.new_plan,
            'trustpilot_status': self.trustpilot_status,
            'new_goals': self.new_goals,
            'session_note_id': self.session_note_id,
            'order_note_id': self.order_note_id,
            'discontinue_medication': self.discontinue_medication,
            'reviewed_at': self.reviewed_at.strftime("%m/%d/%Y") if self.reviewed_at else None,
            'session_exists':True if self.pb_session else False,
            'switch_to_combo_medication': self.switch_to_combo_medication,
            'form_created_sms_sent': self.form_created_sms_sent,
            'form_created_sms_sent_at': self.form_created_sms_sent_at.strftime("%m/%d/%Y %H:%M:%S") if self.form_created_sms_sent_at else None,
            'form_reminder_sms_sent': self.form_reminder_sms_sent,
            'form_reminder_sms_sent_at': self.form_reminder_sms_sent_at.strftime("%m/%d/%Y %H:%M:%S") if self.form_reminder_sms_sent_at else None
        }

    @property
    def weight_trends(self):
        try:
            all_ics = sorted(
                (form for form in self.client_record.form_requests if form.completed_at is not None),
                key=lambda x: x.completed_at,
                reverse=True
            )
            all_vfs = sorted(
                (form for form in self.client_record.virtual_follow_ups if form.completed_at is not None),
                key=lambda x: x.completed_at,
                reverse=True
            )
            all_ics =  [f"{form.completed_at.strftime('%m/%d/%Y')} Weight - {form.weight} lbs" for form in all_ics if form.weight is not None]
            all_vfs =  [f"{form.completed_at.strftime('%m/%d/%Y')} Weight - {form.weight} lbs" for form in all_vfs if form.weight is not None]

            return all_vfs + all_ics
        except AttributeError:
            return self.weight


    @property
    def package_name(self):
        try:
            return self.package.pb_package.name
        except AttributeError:
            return None

    @staticmethod
    def find_or_create(data):
        from app.models import  User
        try:
            virtual_follow_up = VirtualFollowUp.query.filter_by(form_request_id=data['id']).first()
            if virtual_follow_up:
                client_record_id = data.get('clientRecord', '').get('id', '')
                form_id = data.get('form', '').get('id', '')
                started = data.get('started')
                completed = data.get('completed')

                if (not virtual_follow_up.completed) and completed:
                    client_record = ClientRecord.query.get(client_record_id)

                    virtual_follow_up.form_request_data = data
                    virtual_follow_up.completed_at = data.get('dateCompleted')
                    virtual_follow_up.completed = completed
                    virtual_follow_up.service = get_service(client_record.related_tags)
                    virtual_follow_up.status = "Pending"
                    db.session.commit()
                    print(f"Form updated --> {virtual_follow_up.id}")
                    return virtual_follow_up
                else:
                    print("Will update form when completed by client")
                    return virtual_follow_up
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
                virtual_follow_up = VirtualFollowUp(
                    client_record_id=client_record.id,
                    user_id=user_id,
                    form_request_id=data.get('id'),
                    form_id=form_id,
                    form_request_data=data,
                    completed_at=data.get('dateCompleted'),
                    created_at=data.get('dateCreated'),
                    service=get_service(client_record.related_tags),
                    completed=completed
                )
                db.session.add(virtual_follow_up)
                db.session.commit()
                return virtual_follow_up
        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Error: {e}")
            return None

def last_order_date(client_record):
    order = (
        max(
            (order for order in client_record.orders if order.parent_order_id is None),
            key=lambda o: o.order_date,
            default=None
        )
    )
    return order.order_date.strftime("%m/%d/%Y") if order else 'N/A'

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

PR_FORMS = {
    "6729169fd97dc2e0e3624318": {
        "ai_prompt": [
            {"prompt": "IC - HPI", "column": "ic_hpi"},
            {"prompt": "IC - PMH", "column": "ic_pmh"},
            {"prompt": "IC - Message to patient", "column": "message_to_patient"},
            {"prompt": "IC - Assessment and Plan", "column": "ic_assessment_and_plan"}
        ],
        "original_name": "Getting Started: Initial Consultation Form"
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
    "Month to month (Most flexible). Not available for Tirzepatide": "Month to month",
    "3 months. Paid upfront. Save 10%. $597 for Semaglutide, $987 for Tirzepatide": "3 month",
    "9 months. Paid upfront. Save 15%. $1611 for Semaglutide, $2691 for Tirzepatide": "9 month"
}

def after_form_request_create(mapper, connection, target):
    from app.workers import follow_up_form_created
    follow_up_form_created.apply_async(args=[target.id])

def after_form_request_update(mapper, connection, target):
    from app.workers import send_trustpilot_review_worker_vf
    state = db.inspect(target)

    if (state.attrs.status.history.has_changes()
        and target.status == "Reviewed"
        and target.trustpilot_status not in ["Pending", "Sent"]
    ):
        try:
            send_trustpilot_review_worker_vf.apply_async(args=[target.id])
        except Exception as e:
            print(f"Error triggering SMS worker: {e}")

    if state.attrs.status.history.has_changes():
        if target.status in ["Reviewed", "Follow-up"]:
            VirtualFollowUp.query.filter(VirtualFollowUp.id == target.id).update({
                "reviewed_at": datetime.now()
            })

event.listen(VirtualFollowUp, "after_update", after_form_request_update)
event.listen(VirtualFollowUp, "after_insert", after_form_request_create)