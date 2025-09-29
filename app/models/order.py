from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from ..database import db
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship, backref, foreign
from datetime import datetime, timedelta
from sqlalchemy import event, func, case, and_, or_, and_
from sqlalchemy.orm.attributes import get_history
from sqlalchemy.orm.session import Session
from .client_record import ClientRecord, format_phone_number
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Float, ARRAY, Boolean
from app.helpers.medication_dose_helper import STATE_PHARMACY
from .task import Task
import uuid
import re

Statuses = {
    'Shipment Ready for UPS': 'sts_order_shipped',
    'Out for Delivery': 'sts_order_out_delivery',
    'Delivered': 'sts_order_delivered',
    'Label Created': 'sts_label_created'
}

class Order(db.Model):
    __tablename__ = 'order'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    client_record_id = Column(String(24), ForeignKey('client_record.id'), nullable=True)
    order_date = Column(DateTime, nullable=False, default=datetime.utcnow)
    vial_size = Column(Float(), nullable=True)
    initial_dose = Column(Float(), nullable=False)
    units = Column(Float(), nullable=True)
    tracking_number = Column(String(50), nullable=True)
    status = Column(String(50), nullable=True)
    pharmacy = Column(String(100), nullable=True)
    medication = Column(String(100), nullable=True)
    shipping_carrier = Column(String(100), nullable=True)
    order_json = Column(JSONB, nullable=True)
    sms_sent = Column(Boolean(), default=False, nullable=True)
    order_created_email_sent = Column(Boolean(), default=False, nullable=True)
    order_tracking_email_sent = Column(Boolean(), default=False, nullable=True)
    added_to_sheet = Column(Boolean(), default=False, nullable=True)
    parent_order_id = Column(UUID(as_uuid=True), ForeignKey('order.id'), nullable=True)
    ups_status = Column(String(200), nullable=True)
    ups_alert = Column(Boolean(), default=False)
    ups_alert_date = Column(DateTime, nullable=True)
    order_source = Column(String(200), nullable=True)
    order_note_id = Column(String(32), nullable=True)
    goals = Column(String(60), nullable=True)
    reference_order_ids = Column(ARRAY(UUID(as_uuid=True)), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    # created_by = Column(String(200), nullable=True)
    pharmacy_order_id = Column(String(60), nullable=True)
    created_by_user_id = Column(UUID(as_uuid=True), ForeignKey('user.id'), nullable=True)
    sended_to_pharmacy_at = Column(DateTime(), nullable=True)
    send_to_pharmacy_button = Column(Boolean(), default=False)
    quantity = Column(Integer(), nullable=True)
    plan_duration = Column(Integer(), nullable=True)

    is_deleted = Column(Boolean(), default=False, nullable=False)
    deleted_at = Column(DateTime, nullable=True)

    # Relationship for deleted order
    order_deleted_by_user_id = Column(UUID(as_uuid=True), ForeignKey('user.id'), nullable=True)
    order_deleted_by_user = relationship('User', back_populates='order_soft_deleted_by', foreign_keys=[order_deleted_by_user_id])


    created_by_user = relationship('User', back_populates='orders_created', foreign_keys=[created_by_user_id])

    # Relationship for orders sent to pharmacy
    sended_to_pharmacy_by_user_id = Column(UUID(as_uuid=True), ForeignKey('user.id'), nullable=True)
    sended_to_pharmacy_by_user = relationship('User', back_populates='orders_sent_to_pharmacy', foreign_keys=[sended_to_pharmacy_by_user_id])

    # One-to-One Relationships
    form_request_id = Column(UUID(as_uuid=True), ForeignKey('form_requests.id'), unique=True, nullable=True)
    pb_session_id = Column(UUID(as_uuid=True), ForeignKey('pb_sessions.id'), unique=True, nullable=True)

    form_request = relationship('FormRequest', back_populates='order', uselist=False)
    pb_session = relationship('PbSession', back_populates='order', uselist=False)
    child_orders = relationship( 'Order', backref=backref('parent_order', remote_side=[id]), lazy='dynamic')
    sms_logs = relationship('SmsLog', back_populates='order')
    email_logs = relationship('EmailLog', back_populates='order')
    client_record = relationship("ClientRecord", back_populates="orders")
    renewal_request = relationship("RenewalRequest", back_populates="order", uselist=False)

    tasks = relationship(
        "Task",
        primaryjoin=lambda: and_(
            foreign(Task.related_id) == Order.id,
            Task.related_table == "order"
        ),
        viewonly=True
    )
    def __init__(self, order_date, vial_size, initial_dose, tracking_number, status, pharmacy, shipping_carrier, client_record_id, medication, units, order_source, quantity, plan_duration, added_to_sheet=None, order_json = None, parent_order_id = None, sms_sent = False, order_created_email_sent= False, order_tracking_email_sent = False):
        self.order_date = order_date
        self.vial_size = vial_size
        self.initial_dose = initial_dose
        self.units = units
        self.tracking_number = tracking_number
        self.status = status
        self.pharmacy = pharmacy
        self.medication = medication
        self.shipping_carrier = shipping_carrier
        self.client_record_id = client_record_id
        self.parent_order_id = parent_order_id
        self.added_to_sheet = added_to_sheet
        self.order_json = order_json
        self.order_created_email_sent = order_created_email_sent
        self.order_tracking_email_sent = order_tracking_email_sent
        self.order_source = order_source
        self.quantity = quantity
        self.plan_duration = plan_duration

    def get_calculated_package_amount(self):
            from app.models.form_request import calculate_ic_package_amount
            if self.parent_order_id:
                return None

            if self.form_request:
                amount, email_amount = calculate_ic_package_amount(self.form_request)
                if self.form_request.discount_dict:
                    discount_amount = self.form_request.discount_dict.get('amount')
                    return email_amount - discount_amount
                else:
                    return email_amount
            elif self.pb_session:
                medication = self.medication.lower()
                if medication == "semaglutide" or medication == 'semaglutide-methylcobalamin':
                    return 249
                elif medication == "tirzepatide" or medication == 'tirzepatide-methylcobalamin':
                    return 349
                else:
                    return None
            else:
                return None

    def get_associated_invoice_amount(self):
        from app.helpers.practice_better_helper import get_paid_invoice_date_amount
        pb_invoice = None
        if self.pb_session and getattr(self.pb_session, "pb_invoice", None):
            pb_invoice = self.pb_session.pb_invoice
        elif self.form_request and getattr(self.form_request, "pb_invoice", None):
            pb_invoice = self.form_request.pb_invoice
        if pb_invoice:
            payment_date, amount_paid, invoice_created = get_paid_invoice_date_amount(pb_invoice.pb_invoice_metadata)
            if isinstance(amount_paid, str):
                return None, None
            return payment_date, amount_paid
        return None, None

    def amounts_match(self):
        calculated_amount = self.get_calculated_package_amount()
        payment_date, invoice_amount = self.get_associated_invoice_amount()
        if calculated_amount is None or invoice_amount is None:
            return False
        return abs(calculated_amount - invoice_amount) < 0.01

    def to_dict(self):
        payment_date, paid_invoice_amount = self.get_associated_invoice_amount()
        profile = self.client_record.profile if self.client_record.profile else {}
        state = profile.get("address", {}).get("region") if "address" in profile else ""

        shippable = True
        if self.medication.lower() in ['nad+ nasal spray', 'nad+', 'glutathione', 'sermorelin'] and state in STATE_PHARMACY.get("Boothwyn"):
            shippable =  False

        return {
            'is_deleted': self.is_deleted,
            'order_deleted_by_user': self.order_deleted_by_user.user_name if self.order_deleted_by_user else None,
            'deleted_at': self.deleted_at.strftime("%m/%d/%Y %H:%M:%S") if self.deleted_at else None,
            'amounts_match': self.amounts_match(),
            'paid_invoice_amount': paid_invoice_amount,
            'last_payment_date': payment_date,
            'id': str(self.id),
            'state_code': state,
            'shippable': shippable,
            'practice_better_profile': f"https://my.practicebetter.io/#/p/clients/{self.client_record_id}",
            'client_record_id': self.client_record_id,
            'first_name': self.client_record.first_name,
            'last_name': self.client_record.last_name,
            'email': self.client_record.email,
            'verification_status': self.client_record.is_verified(),
            'order_date': self.order_date.strftime("%m/%d/%Y"),
            'medication': self.medication,
            'vial_size': self.vial_size,
            'initial_dose': self.initial_dose,
            'units': self.units,
            'goals': self.goals,
            'tracking_number': self.tracking_number,
            'status': self.status,
            'order_note_id': self.order_note_id,
            'form_request_id': self.form_request_id,
            'pb_session_id': self.pb_session_id,
            'sms_sent': self.sms_sent,
            'order_created_email_sent': self.order_created_email_sent,
            'order_tracking_email_sent': self.order_tracking_email_sent,
            'pharmacy': self.pharmacy,
            'parent_order_id': self.parent_order_id,
            'added_to_sheet': self.added_to_sheet,
            'shipping_carrier': self.shipping_carrier,
            'ups_status': self.ups_status,
            'ups_alert': self.ups_alert,
            'ups_alert_date': self.ups_alert_date,
            'order_source': self.order_source,
            'quantity': self.quantity,
            'plan_duration': self.plan_duration,
            'order_json': self.order_json,
            # 'created_by': self.created_by,
            'pharmacy_order_id': self.pharmacy_order_id,
            'send_to_pharmacy_button':self.send_to_pharmacy_button,
            'created_by': f"{self.created_by_user.first_name} {self.created_by_user.last_name}" if self.created_by_user else None,
            'sms_logs': [
                {
                    'sms_status': log.status,
                    'sms_type': 'Tracking Number',
                    'created_at': log.created_at.strftime("%m/%d/%Y %H:%M:%S")
                } for log in sorted(self.sms_logs, key=lambda log: log.created_at, reverse=True)
            ],
            'email_logs': [
                {
                    'message_id': log.message_id,
                    'template_id': log.template_id,
                    'status': log.status,
                    'created_at': log.created_at.strftime("%m/%d/%Y %H:%M:%S"),
                    'body': log.body,
                    'name': log.name
                } for log in sorted(self.email_logs, key=lambda log: log.created_at, reverse=True)
            ],
            'created_at': self.created_at.strftime("%m/%d/%Y %H:%M:%S"),
            'updated_at': self.updated_at.strftime("%m/%d/%Y %H:%M:%S"),
            'pb_form_id': self.form_request.form_request_id if self.form_request else None,
        }
    def to_report(self):
        return {
            'first_name': self.client_record.first_name,
            'last_name': self.client_record.last_name,
            'email': self.client_record.email,
            'order_date': self.order_date.strftime("%m/%d/%Y"),
            'tracking_number': self.tracking_number,
            'pharmacy': self.pharmacy,
            'shipping_carrier': self.shipping_carrier,
            'initial_dose': self.initial_dose,
            'medication': self.medication,
            'goals': self.goals,
            'status': self.ups_status,
        }

def identify_carrier(tracking_number):
    ups_pattern = r'^1Z[A-Z0-9]{16}$'
    fedex_pattern_12 = r'^\d{12}$'
    fedex_pattern_15 = r'^\d{15}$'
    if re.match(ups_pattern, tracking_number):
        return "UPS"
    elif re.match(fedex_pattern_12, tracking_number) or re.match(fedex_pattern_15, tracking_number):
        return "FedEx"
    else:
        return "Unknown Carrier"


def after_create_listener(mapper, connection, target):
    session = db.session.object_session(target)
    print("After Create :--> Trigger is turned off.")
    ten_days_ago = datetime.utcnow() - timedelta(days=10)

    if target.parent_order_id is None:
        update_data = {'send_to_pharmacy_button': True}
        session.query(Order).filter_by(id=target.id).update(update_data)

    if target.order_date < ten_days_ago:
        return "Order was not created in the last ten days"

    if target.parent_order_id:
        return "Child order; SMS and email notifications are only sent to parent orders."

def after_update_listener(mapper, connection, target):
    from app.workers import (
        send_tracking_number_email,
        send_email_sms_for_tracking_number,
        update_ghl_tag_job,
        update_status_in_sheet_job,
        send_email_sms_for_order_delievered,
        send_email_sms_for_order_creation
    )
    from app.workers.jobs.practice_better_job import update_client_tag

    if target.parent_order_id:
        return "Child order; SMS and email notifications are only sent to parent orders."

    pharmacy_order_id_change = get_history(target, 'pharmacy_order_id')
    if pharmacy_order_id_change.has_changes() and target.pharmacy_order_id:
        update_client_tag.apply_async(args=[target.client_record_id, "67a0af99105dfa0e048113cf"])
        send_email_sms_for_order_creation.apply_async(args=[target.id])

    tracking_number_history = get_history(target, 'tracking_number')
    if tracking_number_history.has_changes() and target.tracking_number:
        Order.query.filter(Order.id == target.id).update({
            "shipping_carrier": identify_carrier(target.tracking_number)
        })
        if target.order_date > datetime(2025, 1, 2):
            client_record = target.client_record
            lower_shipping_carrier = target.shipping_carrier.lower() if target.shipping_carrier else ""
            tracking_url = ""
            if lower_shipping_carrier == "ups":
                tracking_url = f"https://www.ups.com/track?tracknum={target.tracking_number}"
            elif lower_shipping_carrier == "fedex":
                tracking_url = f"https://www.fedex.com/wtrk/track/?tracknumbers={target.tracking_number}"
            else:
                return "NO Tracking Number service evaluated"

            email_placeholders = {
                "first_name": client_record.first_name,
                "tracking_number": target.tracking_number,
                "shipping_carrier": target.shipping_carrier,
                "lower_shipping_carrier": lower_shipping_carrier,
                "tracking_url": tracking_url
            }
            send_tracking_number_email.apply_async(
                args=[client_record.id, client_record.email, email_placeholders, target.id]
            )
            send_email_sms_for_tracking_number.apply_async(args=[target.id])

    if target.tracking_number:
        ups_status_history = get_history(target, 'ups_status')
        if ups_status_history.has_changes():
            old_ups_status = ups_status_history.deleted[0] if ups_status_history.deleted else None
            new_ups_status = target.ups_status
            update_status_in_sheet_job.apply_async(args=[target.tracking_number, new_ups_status])

            if new_ups_status == "Delivered":
                ### send_email_sms_for_order_delievered.apply_async(args=[target.id])
                update_client_tag.apply_async(args=[target.client_record_id, "67a0afa5105dfa0e04812e81"])

            if (new_ups_status in Statuses) and (old_ups_status != new_ups_status):
                status_tag = Statuses[new_ups_status]
                contact_id = target.client_record.go_high_level_id
                update_ghl_tag_job.apply_async(args=[contact_id, status_tag, target.id])
                print(f"Triggered update for order {target.id}: ups_status changed from '{old_ups_status}' to '{new_ups_status}' and status_tag set to '{status_tag}'")

def after_flush_listener(session, flush_context):
    for instance in session.new:
        if isinstance(instance, Order):
            after_create_listener(None, None, instance)
    for instance in session.dirty:
        if isinstance(instance, Order):
            after_update_listener(None, None, instance)

def before_flush_listener(session, flush_context, sender):
    for instance in session.new:
        if isinstance(instance, Order):
            if not instance.status:
                instance.status = "Pending"
            if not instance.ups_status:
                instance.ups_status = "Pending"

def after_delete_listener(mapper, connection, target):
    from app.workers.jobs.practice_better_job import update_client_tag

    if target.parent_order_id:
        return "Child order; SMS and email notifications are only sent to parent orders."

    update_client_tag.apply_async(args=[target.client_record_id, "67a0afb6105dfa0e04815cc7"])
    print(f"Order deleted: {target.id}")

def before_insert_listener(mapper, connection, target):
    session = db.session.object_session(target)
    from app.models import Blacklist
    from app.workers import send_verification_pending_alert_to_support, update_client_tag, send_email_to_support_for_blacklisted_patient_worker
    client_record = ClientRecord.query.filter(ClientRecord.id == target.client_record_id).first()

    if target.parent_order_id:
        return "Child order; SMS and email notifications are only sent to parent orders."

    if (not(client_record.id_uploaded or client_record.stripe_verification)) and (target.order_source == "System Generated - IC"):
        update_client_tag.apply_async(args=[client_record.id, "67ac7b20105dfa0e047aa322"])
        send_verification_pending_alert_to_support.apply_async(args=[client_record.id])
        raise IntegrityError(
            'Cannot create order. ClientRecord id_uploaded is not set to True.',
            params=None,
            orig="ID missing. Email sent to support. Reminder system triggered."
        )

    profile = client_record.profile.get("address", {}) if client_record.profile else {}
    mobile_phone = format_phone_number(client_record.mobile_phone) if client_record.mobile_phone else ""
    email = client_record.email if client_record.email else ""
    country_val = (profile.get('country') or "").lower()
    normalized_country = 'us' if country_val in {'us', 'united states'} else country_val

    blacklist_query = Blacklist.query.filter(
            or_(
                and_(Blacklist.category == 'Email', func.lower(Blacklist.value) == email),
                and_(Blacklist.category == 'Mobile', func.lower(Blacklist.value) == mobile_phone),
                and_(
                    Blacklist.category == 'Address',
                    func.lower(func.coalesce(Blacklist.address['street'].astext, '')) == (profile.get('street') or "").lower(),
                    func.lower(func.coalesce(Blacklist.address['city'].astext, '')) == (profile.get('locality') or "").lower(),
                    func.lower(func.coalesce(Blacklist.address['state'].astext, '')) == (profile.get('region') or "").lower(),
                    func.lower(func.coalesce(Blacklist.address['postal_code'].astext, '')) == (profile.get('postalCode') or "").lower(),
                    or_(
                        func.lower(func.coalesce(Blacklist.address['country'].astext, '')) == normalized_country,
                        func.lower(func.coalesce(Blacklist.address['country'].astext, '')) == country_val
                    )
                )
            )
        )
    if blacklist_query.first():
        update_data = {'blacklisted': True}
        session.query(ClientRecord).filter_by(id=client_record.id).update(update_data)
        send_email_to_support_for_blacklisted_patient_worker.apply_async(args=[client_record.id])
        raise IntegrityError(
            'Cannot create order. ClientRecord is blacklisted.',
            params=None,
            orig="Blacklisted detail found."
        )

event.listen(Order, 'before_insert', before_insert_listener)
event.listen(Session, 'before_flush', before_flush_listener)
event.listen(Session, 'after_flush', after_flush_listener)
event.listen(Order, 'after_delete', after_delete_listener)
