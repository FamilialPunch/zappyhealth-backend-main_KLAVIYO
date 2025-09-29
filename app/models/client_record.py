from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.ext.mutable import MutableList
from ..database import db
from sqlalchemy.orm import relationship, Session, foreign
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from sqlalchemy import event, ForeignKey, and_
from .tag import Tag
from .task import Task
import json
import os, re
location_id = os.getenv("GO_HIGH_LEVEL_LOCATION_ID")

class ClientRecord(db.Model):

    id = db.Column(db.String(24), primary_key=True)
    related_tags = db.Column(db.ARRAY(db.String(24)))
    date_created = db.Column(db.DateTime, nullable=False)
    time_zone = db.Column(db.String(50))
    user_id = db.Column(db.String(24))
    user_email = db.Column(db.String(255))
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    email = db.Column(db.String(255))
    mobile_phone = db.Column(db.String(20))
    cancel_tag = db.Column(db.Boolean, nullable=False, default=False)
    profile = db.Column(JSONB, nullable=True)
    is_child_record = db.Column(db.Boolean, nullable=False, default=False)
    is_active = db.Column(db.Boolean, nullable=False, default=False)
    invitation_sent = db.Column(db.Boolean, nullable=False, default=False)
    ## 48 hour reminder checker
    verification_reminder = db.Column(db.Boolean, nullable=False, default=False)
    status = db.Column(db.String(50))
    record_created = db.Column(db.DateTime)
    record_modified = db.Column(db.DateTime)
    last_activity_date = db.Column(db.DateTime)
    go_high_level_id = db.Column(db.String(100))
    pro_rx_id = db.Column(db.String(100))
    id_uploaded = db.Column(db.Boolean, default=False)
    absolute_id = db.Column(db.Integer, nullable=True)
    id_verification_reminder_sent_at = db.Column(db.DateTime, nullable=True)
    phone_number_kc = db.Column(db.String(20), nullable=True)
    blacklisted = db.Column(db.Boolean, default=False)
    notification_consent = db.Column(db.Boolean, nullable=True)
    stripe_verification = db.Column(db.Boolean, default=False)
    stripe_id = db.Column(db.String(200))
    insurance = db.Column(db.Boolean, default=False)
    insurance_tracking = db.Column(MutableList.as_mutable(JSONB), default=list)
    stripe_client_secret = db.Column(db.String(200))
    verification_email_count = db.Column(db.Integer(), default=0)
    intercom_id = db.Column(db.String(32), nullable = True)
    marked_verified_at = db.Column(db.DateTime, nullable=True)
    marked_verified_by_user_id = db.Column(UUID(as_uuid=True), db.ForeignKey('user.id'), nullable=True)
    marked_verified_by_user = relationship('User', back_populates='client_marked_verified_by', foreign_keys=[marked_verified_by_user_id])

    followup_email_enabled = db.Column(db.Boolean, nullable=False, default=True)
    followup_email_disabled_by_user_id = db.Column(UUID(as_uuid=True), db.ForeignKey('user.id'), nullable=True)
    followup_email_disabled_by_user = relationship('User', back_populates='client_followup_email_disabled_by', foreign_keys=[followup_email_disabled_by_user_id])
    followup_email_disabled_at = db.Column(db.DateTime, nullable=True)

    password_hash = db.Column(db.String(255), nullable=True)
    email_confirmed = db.Column(db.Boolean, nullable=False, default=False)
    email_confirmation_token = db.Column(db.String(100), nullable=True)
    password_reset_token = db.Column(db.String(100), nullable=True)
    password_reset_expiry = db.Column(db.DateTime, nullable=True)

    sessions = relationship("Session", back_populates="client_record")
    crisp_sessions = relationship("CrispSession", back_populates="client_record")
    test_sessions = relationship("TestSession", back_populates="client_record")
    orders = relationship("Order", back_populates="client_record")
    email_logs = relationship("EmailLog", back_populates="client_record")
    sms_logs = relationship("SmsLog", back_populates="client_record")
    check_ins = relationship("CheckIn", back_populates="client_record")
    form_requests = relationship("FormRequest", back_populates="client_record")
    virtual_follow_ups = relationship("VirtualFollowUp", back_populates="client_record")
    pb_sessions = relationship("PbSession", back_populates="client_record")
    pb_tasks = relationship("PbTask", back_populates="client_record")
    pb_invoices = relationship("PbInvoice", back_populates="client_record")
    pb_client_packages = relationship("PbClientPackage", back_populates="client_record")
    renewal_requests = relationship("RenewalRequest", back_populates="client_record")

    tasks = relationship(
        "Task",
        primaryjoin=lambda: and_(
            foreign(Task.related_id) == ClientRecord.id,
            Task.related_table == "client_record"
        ),
        viewonly=True
    )

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str):
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        profile = self.profile if self.profile else {}
        state = profile.get("address", {}).get("region") if "address" in profile else ""
        return {
            'id': self.id,
            'blacklisted': self.blacklisted,
            'related_tags': get_tags(self.related_tags),
            'date_created': self.date_created.isoformat(),
            'time_zone': self.time_zone,
            'user_id': self.user_id,
            'user_email': self.user_email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'email': self.email,
            'insurance': self.insurance,
            'insurance_tracking': self.insurance_tracking,
            'verification_reminder': self.verification_reminder,
            'mobile_phone': self.mobile_phone,
            'phone_number_kc': self.phone_number_kc,
            'age': calculate_age(self),
            'profile': self.profile,
            'intercom_id': self.intercom_id,
            'state_code': state,
            'cancel_tag': self.cancel_tag,
            'absolute_id': self.absolute_id,
            'previous_order': previous_order(self),
            'medication': medication(self),
            'tracking_number': tracking_number(self),
            'order_status': order_status(self),
            'is_child_record': self.is_child_record,
            'is_active': self.is_active,
            'invitation_sent': self.invitation_sent,
            'marked_verified_at': self.marked_verified_at,
            'marked_verified_by_user': self.marked_verified_by_user.user_name if self.marked_verified_by_user else None,
            'followup_email_enabled': self.followup_email_enabled,
            'followup_email_disabled_at': self.followup_email_disabled_at,
            'followup_email_disabled_by_user': self.followup_email_disabled_by_user.user_name if self.followup_email_disabled_by_user else None,
            'status': self.status,
            'notification_consent': self.notification_consent,
            'pro_rx_id': self.pro_rx_id,
            'record_created': self.record_created.isoformat(),
            'record_modified': self.record_modified.isoformat(),
            'ghl': f"https://app.gohighlevel.com/v2/location/{location_id}/contacts/detail/{self.go_high_level_id}" if self.go_high_level_id else None,
            'last_activity_date': self.last_activity_date.isoformat() if self.last_activity_date else None,
            'verification_status': (self.stripe_verification or self.id_uploaded),
            'verification_link_sent_at': self.id_verification_reminder_sent_at.strftime('%Y-%m-%dT%H:%M:%SZ') if self.id_verification_reminder_sent_at else None
        }
    def to_report(self):
        return {
            'id': self.id,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'email': self.email,
            'mobile_phone': self.mobile_phone,
            'related_tags': get_tags(self.related_tags),
            'time_zone': self.time_zone,
            'status': self.status,
            'date_created': self.date_created.isoformat(),
        }

    def is_verified(self):
        return (self.stripe_verification or self.id_uploaded)

    def __repr__(self):
        return f"<ClientRecord id={self.id} user_email={self.user_email}>"

def get_tags(tag_ids):
    tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    return [tag.to_dict()['name'] for tag in tags]

def format_phone_number(phone_number: str) -> str:
    digits = re.sub(r'\D', '', phone_number)
    if len(digits) == 11 and digits.startswith('1'):
        digits = digits[1:]
    return digits if len(digits) == 10 else None

def find_or_create_client_record(data):
    """
    Finds a ClientRecord by ID or creates it if it doesn't exist.

    Args:
        data (dict): The data to insert or update in the ClientRecord.

    Returns:
        ClientRecord: The found or created/updated ClientRecord object.
    """
    try:
        # Find the existing record
        record = ClientRecord.query.filter_by(id=data['id']).first()
        mobile_phone = data.get('profile', {}).get('mobilePhone')
        phone_number_kc = format_phone_number(mobile_phone) if mobile_phone else None


        if record:
            # Update the existing record if found
            record.related_tags = [tag.get('id') for tag in data.get('relatedTags', [])]
            record.date_created = data.get('dateCreated')
            record.time_zone = data.get('profile', {}).get('timeZone')
            record.user_id = data.get('client', {}).get('id')
            record.user_email = data.get('client', {}).get('emailAddress')
            record.first_name = data.get('profile', {}).get('firstName')
            record.last_name = data.get('profile', {}).get('lastName')
            record.email = data.get('profile', {}).get('emailAddress')
            record.mobile_phone = mobile_phone
            record.phone_number_kc = phone_number_kc
            record.profile = data.get('profile', {})
            record.is_child_record = data.get('isChildRecord')
            record.is_active = data.get('isActive')
            record.invitation_sent = data.get('invitationSent')
            record.status = data.get('status')
            record.record_created = data.get('dateCreated')
            record.record_modified = data.get('dateModified')
            record.last_activity_date = data.get('lastActivityDate')
            db.session.commit()
        else:
            # Create a new record if not found
            record = ClientRecord(
                id=data.get('id'),
                related_tags=[tag.get('id') for tag in data.get('relatedTags', [])],
                date_created=data.get('dateCreated'),
                time_zone=data.get('profile', {}).get('timeZone'),
                user_id=data.get('client', {}).get('id'),
                user_email=data.get('client', {}).get('emailAddress'),
                first_name=data.get('profile', {}).get('firstName'),
                last_name=data.get('profile', {}).get('lastName'),
                email=data.get('profile', {}).get('emailAddress'),
                mobile_phone=mobile_phone,
                phone_number_kc = phone_number_kc,
                profile=data.get('profile', {}),
                is_child_record=data.get('isChildRecord'),
                is_active=data.get('isActive'),
                invitation_sent=data.get('invitationSent'),
                status=data.get('status'),
                record_created=data.get('dateCreated'),
                record_modified=data.get('dateModified'),
                last_activity_date=data.get('lastActivityDate')
            )
            db.session.add(record)
            db.session.commit()

        return record
    except SQLAlchemyError as e:
        db.session.rollback()
        print(f"Error: {e}")
        return None

def latest_parent_order(client):
    return max(
        (order for order in client.orders if order.parent_order_id is None),
        key=lambda order: order.order_date,
        default=None
    )

def tracking_number(client):
    order = latest_parent_order(client)
    if order:
        return order.tracking_number

def order_status(client):
    order = latest_parent_order(client)
    if order:
        return order.ups_status

def previous_order(client):
    order = latest_parent_order(client)
    if order:
        return getattr(order.order_date, 'strftime', lambda x: None)("%m/%d/%Y")

def medication(client):
    order = latest_parent_order(client)
    if order:
        return order.medication

def calculate_age(record):
    if record.profile and record.profile.get('dayOfBirth', ''):
        dob_str = record.profile.get('dayOfBirth', '')
        try:
            dob = datetime.strptime(dob_str, "%Y-%m-%d")
        except ValueError:
            return "Invalid Date Format"

        formatted_dob = dob.strftime("%m/%d/%Y")
        today = datetime.now()
        age = today.year - dob.year
        if (today.month, today.day) < (dob.month, dob.day):
            age -= 1
        return str(age)
    else:
        return "Not Available"

def handle_created_client_record(instance):
    from app.workers.client_record_worker import send_email_sms_for_identity_verification_link, update_ghl_customer_tag_job
    from app.workers.jobs.practice_better_job import update_client_tag
    print(f"ClientRecord is created --> {instance.first_name} {instance.last_name} --> {instance.id}")
    send_email_sms_for_identity_verification_link.apply_async(
        args=[instance.id]
    )
    ### Added 'New-lead' and 'Not Verified' tags --> PB
    update_client_tag.apply_async(args=[instance.id, ["66bb973fe8a536d9708775c1", "67ce8b13174c3b568a92b80c"]])

    ### Added 'New-lead' and 'Not Verified' tags --> GHL
    update_ghl_customer_tag_job.apply_async(args=[instance.id, ["New Lead", "Not Verified"], True])

def handle_updated_client_record(instance):
    print(f"ClientRecord is updated --> {instance.first_name} {instance.last_name} --> {instance.id}")

def after_commit_listener(session, flush_context):
    try:
        created_instances = list(session.new)
        updated_instances = list(session.dirty)

        for instance in created_instances:
            if isinstance(instance, ClientRecord):
                handle_created_client_record(instance)

        for instance in updated_instances:
            if isinstance(instance, ClientRecord):
                handle_updated_client_record(instance)
    except Exception as e:
        print(f"Error in after_commit_listener: {e}")

event.listen(Session, 'after_flush', after_commit_listener)
