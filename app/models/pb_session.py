from sqlalchemy import Column, String, DateTime, Boolean, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
import uuid
from sqlalchemy import event, and_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import relationship, foreign
from ..database import db
from .client_record import ClientRecord
from .task import Task

class PbSession(db.Model):
    __tablename__ = 'pb_sessions'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    client_record_id = Column(String(24), ForeignKey('client_record.id'), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey('user.id'), nullable=True)
    pb_invoice_id = Column(UUID(as_uuid=True), ForeignKey('pb_invoices.id'), nullable=True)
    virtual_follow_up_id = Column(UUID(as_uuid=True), ForeignKey('virtual_follow_ups.id'), unique=True, nullable=True)
    form_request_id = Column(UUID(as_uuid=True), ForeignKey('form_requests.id'), unique=True, nullable=True)
    session_id = Column(String(), unique=True, nullable=False)
    date_created = Column(DateTime, default=datetime.utcnow, nullable=False)
    session_date = Column(DateTime, nullable=False)
    upcoming = Column(Boolean, default=True)
    cancelled = Column(Boolean, default=False)
    order_placed = Column(Boolean, default=False)
    no_order_required = Column(Boolean, default=False)
    other_medication_notification = Column(Boolean, default=False)
    time_zone = Column(String(50))
    duration = Column(Integer())
    service_type = Column(String(50))
    confirmation_status = Column(String(50))
    client_confirmation_status = Column(String(50))
    session_type = Column(String(500), nullable=False)
    session_data = Column(JSONB, nullable=True)

    session_reminder = Column(Boolean(), nullable=False, default=False)
    session_reminder_sent_at = Column(DateTime(), nullable=True)

    user = relationship("User", back_populates="pb_sessions")
    order = relationship("Order", back_populates="pb_session", uselist=False)
    pb_invoice = relationship("PbInvoice", back_populates="pb_session", uselist=False)
    client_record = relationship("ClientRecord", back_populates="pb_sessions")
    form_request = relationship("FormRequest", back_populates="pb_session", uselist=False)
    virtual_follow_up = relationship("VirtualFollowUp", back_populates="pb_session", uselist=False)


    tasks = relationship(
        "Task",
        primaryjoin=lambda: and_(
            foreign(Task.related_id) == PbSession.id,
            Task.related_table == "pb_sessions"
        ),
        viewonly=True
    )
    def __repr__(self):
        return f"<PbSession {self.id} {self.session_id}>"

    def __init__(self, client_record_id, session_id, user_id, session_date, upcoming=True, cancelled=False,
                 time_zone=None, duration=None, service_type=None, confirmation_status=None,
                 client_confirmation_status=None, session_type=None, session_data=None):
        self.client_record_id = client_record_id
        self.session_id = session_id
        self.user_id = user_id
        self.session_date = session_date
        self.upcoming = upcoming
        self.cancelled = cancelled
        self.time_zone = time_zone
        self.duration = duration
        self.service_type = service_type
        self.confirmation_status = confirmation_status
        self.client_confirmation_status = client_confirmation_status
        self.session_type = session_type
        self.session_data = session_data

    def to_dict(self):
        client_record = self.client_record
        consultant = self.user
        profile = self.client_record.profile if self.client_record.profile else {}
        state = profile.get("address", {}).get("region") if "address" in profile else ""
        return {
            'id': str(self.id),
            'session_id': self.session_id,
            'date_created': self.date_created,
            'first_name': client_record.first_name,
            'last_name': client_record.last_name,
            'cancel_tag': client_record.cancel_tag,
            'verification_status': self.client_record.is_verified(),
            'email': client_record.email,
            'session_reminder': self.session_reminder,
            'session_reminder_sent_at': self.session_reminder_sent_at,
            'state': state,
            'consultant': f"{getattr(consultant, 'first_name', '')} {getattr(consultant, 'last_name', '')}",
            'session_date': self.session_date.strftime("%m/%d/%Y"),
            'upcoming': self.upcoming,
            'ic_form': str(self.form_request.id) if self.form_request else None,
            'cancelled': self.cancelled,
            'time_zone': self.time_zone,
            'duration': self.duration,
            'user_id': self.user_id,
            'no_order_required': self.no_order_required,
            'service_type': self.service_type,
            'session_type': self.session_type,
            'confirmation_status': self.confirmation_status,
            'client_confirmation_status': self.client_confirmation_status,
            'client_record_id': self.client_record_id,
            'pb_invoice_id': self.pb_invoice.pb_invoice_id if self.pb_invoice else None,
            'pb_invoice_dict':self.pb_invoice.to_dict() if self.pb_invoice else None,
            'placed_order': self.order_placed,
            'followup': self.virtual_follow_up.to_dict() if self.virtual_follow_up else None
        }

    def to_report(self):
        return {
            'id': str(self.id) if self.id else 'N/A',
            'name': f"{self.client_record.first_name or 'N/A'} {self.client_record.last_name or 'N/A'}",
            'email': self.client_record.email or 'N/A',
            'client_record_id': self.client_record_id or 'N/A',
            'session_date':self.session_date.strftime("%m/%d/%Y"),
            'form_request_id': self.virtual_follow_up.form_id if self.virtual_follow_up else 'N/A',
            'ai_processed': self.virtual_follow_up.ai_processed if self.virtual_follow_up and self.virtual_follow_up.ai_processed is not None else None,
            'completed': self.virtual_follow_up.completed if self.virtual_follow_up else None,
            'completed_at': self.virtual_follow_up.completed_at.strftime("%m/%d/%Y") if self.virtual_follow_up and self.virtual_follow_up.completed_at else None,
            'consultant': get_consultant_name(self) or 'N/A',
            'session_type': self.session_type or 'N/A',
            'order_schedule': True if self.virtual_follow_up and self.virtual_follow_up.order_date is not None else False,
            'order_placed': self.virtual_follow_up.order_placed if self.virtual_follow_up else None,
            'reviewed_status': True if self.virtual_follow_up and self.virtual_follow_up.status == "Reviewed" else False,
            'reviewed_at': self.virtual_follow_up.reviewed_at.strftime("%m/%d/%Y") if self.virtual_follow_up and self.virtual_follow_up.reviewed_at else None,
            'has_session_note': self.virtual_follow_up.has_session_note if self.virtual_follow_up else None
        }


    @staticmethod
    def find_or_create(data):
        from app.models import  User
        try:
            pb_session = PbSession.query.filter_by(session_id=data['id']).first()
            user_id = User.query.filter_by(pb_consultant_id=data.get('consultant').get('id')).first().id

            if pb_session:
                pb_session.session_date = data.get('sessionDate', pb_session.session_date)
                pb_session.upcoming = data.get('upcoming', pb_session.upcoming)
                pb_session.cancelled = data.get('cancelled', pb_session.cancelled)
                pb_session.time_zone = data.get('timeZone', pb_session.time_zone)
                pb_session.duration = data.get('duration', pb_session.duration)
                pb_session.service_type = data.get('serviceType', pb_session.service_type)
                pb_session.confirmation_status = data.get('confirmationStatus', pb_session.confirmation_status)
                pb_session.client_confirmation_status = data.get('clientConfirmationStatus', pb_session.client_confirmation_status)
                pb_session.session_data = data
                pb_session.user_id = user_id
                db.session.commit()
                print(f"Session updated --> {pb_session.id}")
                return pb_session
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

                new_pb_session = PbSession(
                    client_record_id=client_record.id,
                    session_id=data['id'],
                    user_id=user_id,
                    session_date=data['sessionDate'],
                    upcoming=data.get('upcoming', True),
                    cancelled=data.get('cancelled', False),
                    time_zone=data.get('timeZone'),
                    duration=data.get('duration'),
                    service_type=data.get('serviceType'),
                    confirmation_status=data.get('confirmationStatus'),
                    client_confirmation_status=data.get('clientConfirmationStatus'),
                    session_type=data.get('service', {}).get('name'),
                    session_data=data,
                )
                db.session.add(new_pb_session)
                db.session.commit()
                print(f"Session created --> {new_pb_session.id}")
                return new_pb_session
        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Error: {e}")
            return None

def after_create_pb_session(mapper, connection, target):
    from app.workers.jobs.google_sheet_job import update_ic_sheet_worker
    session = db.session.object_session(target)
    state = db.inspect(target)
    try:
        if target.form_request:
            pass
            # update_ic_sheet_worker.apply_async(args=[target.client_record_id, "Sessions", "Yes"])
    except Exception as e:
        session.rollback()
        print(f"Error Updating check sheet: {e} : {e}")

event.listen(PbSession, 'after_insert', after_create_pb_session)

def get_consultant_name(self):
    consultant = self.user
    return f"{consultant.first_name if consultant and consultant.first_name else 'N/A'} {consultant.last_name if consultant and consultant.last_name else 'N/A'}"
