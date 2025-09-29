import os
from datetime import datetime, time, timedelta
from sqlalchemy import and_
from dotenv import load_dotenv
load_dotenv()

from app.models import SmsLog, Order, EmailLog, FormRequest, VirtualFollowUp, Document, ClientRecord
from app.database import db
from app.services import add_country_code
from app.helpers.email_and_sms_helper import (
    send_verification_sms,
    send_tracking_sms,
    send_tracking_email,
    send_trustpilot_sms,
    send_trustpilot_email,
    send_session_note_sms,
    send_order_creation_email,
    send_order_creation_sms,
    send_order_delievered_sms,
    send_order_delievered_email,
    send_identity_verification_link,
    send_verification_pending_alert_email_to_support,
    send_identity_verification_link_to_support,
    send_email_for_non_availability_of_documents,
    send_email_for_non_availability_of_documents_to_patient,
    send_email_for_blacklisted_patient,
    send_first_welcome_message,
    send_email_to_notify_team_for_new_customer_ic_submission
)

from config import Config
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")
VERIFY_DOMAIN = os.getenv("VERIFY_DOMAIN")

def send_session_note_sms_for_ic(id):
    from app.services import generate_review_link

    form = FormRequest.query.filter_by(id=id).first()
    to_number = add_country_code(form.client_record)
    from_number = TWILIO_PHONE_NUMBER

    if Config.is_production() and form.session_note_id:
        link = f"https://my.practicebetter.io/#/u/notes/{form.session_note_id}/view"
        send_session_note_sms(form.client_record, to_number, from_number, link)
        form.session_note_sms_send = True
        db.session.commit()
    else:
        print(f"Missing Client Record or invalid environment for client {form.client_record}")

def send_sms_and_email_for_identity_verification_link(client_record_id):
    client_record = ClientRecord.query.get(client_record_id)
    is_production = Config.is_production()
    to_number = add_country_code(client_record)
    from_number = TWILIO_PHONE_NUMBER
    if is_production:
        stripe_link = f"{VERIFY_DOMAIN}/initiate/{client_record.id}"
        client_record.id_verification_reminder_sent_at = datetime.utcnow()
        db.session.commit()
        status = send_verification_sms(client_record, to_number, from_number, stripe_link)
        if status:
            return True
        else:
            return False
    else:
        return False

def send_sms_first_welcome_message(client_record_id):
    client_record = ClientRecord.query.get(client_record_id)
    if not client_record:
        return False

    is_production = Config.is_production()
    to_number = add_country_code(client_record)
    from_number = TWILIO_PHONE_NUMBER
    profile = client_record.profile or {}
    state = profile.get("address", {}).get("region", "")

    # Only send in production and NOT for Texas clients
    if is_production and state != "TX":
        return bool(send_first_welcome_message(client_record, to_number, from_number))
    return False

def send_sms_and_email_for_order_tracking(order_id):
    order = Order.query.get(order_id)

    if order.parent_order_id:
        return "Child order; SMS and email notifications are only sent to parent orders."

    is_production = Config.is_production()
    environment = os.getenv('APP_ENVIRONMENT')
    client_record = order.client_record
    to_number = add_country_code(client_record)
    from_number = TWILIO_PHONE_NUMBER
    tracking_number = order.tracking_number.strip() if order.tracking_number else None
    any_sms_logs = SmsLog.query.filter_by(order_id=order.id).first()
    any_email_logs = EmailLog.query.filter_by(order_id=order.id).first()

    if tracking_number and is_production:
        if tracking_number not in ['N/A', 'CANCEL']:
            if not order.sms_sent:
                send_tracking_sms(order, client_record, to_number, from_number, tracking_number)
            else:
                print(f"SMS already sent for order {order.id}. Log: {any_sms_logs}")

            # if not order.order_tracking_email_sent:
            #     send_tracking_email(order, client_record)
            # else:
            #     print(f"Email already sent for order {order.id}. Log: {any_email_logs}")
        else:
            print(f"Tracking is not valid for order {order.id} --> {tracking_number}")

    else:
        print(f"Missing tracking number or invalid environment for order {order.id}")
        print(f"Environment --> {environment}")

def send_trustpilot_review_ic(id):
    from app.services import generate_review_link

    form = FormRequest.query.filter_by(id=id).first()
    to_number = add_country_code(form.client_record)
    from_number = TWILIO_PHONE_NUMBER

    if Config.is_production():
        link = generate_review_link(form.client_record.email, form.client_record.first_name)
        send_trustpilot_sms(form.client_record, to_number, from_number, link)
        send_trustpilot_email(form.client_record)
        form.trustpilot_status = 'Sent'
        db.session.commit()
    else:
        print(f"Missing Client Record or invalid environment for client {form.client_record}")

def send_trustpilot_review_vf(id):
    from app.services import generate_review_link

    form = VirtualFollowUp.query.filter_by(id=id).first()
    to_number = add_country_code(form.client_record)
    from_number = TWILIO_PHONE_NUMBER

    if Config.is_production():
        link = generate_review_link(form.client_record.email, form.client_record.first_name)
        send_trustpilot_sms(form.client_record, to_number, from_number, link)
        send_trustpilot_email(form.client_record)
        form.trustpilot_status = 'Sent'
        db.session.commit()
    else:
        print(f"Missing Client Record or invalid environment for client {form.client_record}")

def send_sms_and_email_for_order_delievered(order_id):
    order = Order.query.get(order_id)

    if order.parent_order_id:
        return "Child order; SMS and email notifications are only sent to parent orders."

    is_production = Config.is_production()
    environment = os.getenv('APP_ENVIRONMENT')
    client_record = order.client_record
    to_number = add_country_code(client_record)
    from_number = TWILIO_PHONE_NUMBER

    if is_production and order.order_note_id:
        send_order_delievered_sms(order, client_record, to_number, from_number)
        send_order_delievered_email(order, client_record)
    else:
        print(f"Missing tracking number or invalid environment for order {order.id}")
        print(f"Environment --> {environment}")

# def send_email_for_non_availability_of_ids_48_hours(client_record_id):
#     client_record = ClientRecord.query.get(client_record_id)
#     template_id = "d-d7ac0096002f417da4812cdf4add52f2"
#     is_production = Config.is_production()
#     environment = os.getenv('APP_ENVIRONMENT')
#     documents = Document.query.filter_by(resource="ClientRecord", resource_id=client_record.id).all()
#     if is_production and (not documents):
#         send_email_for_non_availability_of_documents(client_record, template_id)
#     else:
#         print(f"Environment --> {environment}")

def send_email_to_support_for_blacklisted_patient(client_record_id):
    client_record = ClientRecord.query.get(client_record_id)
    template_id = "d-9aa354789e0a4d8f869c2358e1d5c7bd"
    is_production = Config.is_production()
    environment = os.getenv('APP_ENVIRONMENT')
    if is_production:
        send_email_for_blacklisted_patient(client_record, template_id)
    else:
        print(f"Environment --> {environment}")

def sent_email_to_notify_support_team_for_new_customer(client_record_id):
    from app.services import create_conversation, update_conversation, create_intercom_contact
    client_record = ClientRecord.query.get(client_record_id)

    status, intercom_id, message = create_intercom_contact(client_record)
    if status and intercom_id:
        client_record.intercom_id = intercom_id
        db.session.commit()
        # add_tag_to_leads(intercom_id)
        status, conversation_id, message = create_conversation(client_record_id)
        if status and conversation_id:
            update_conversation(client_record_id, conversation_id)
    template_id = "d-b11eae26ccbd4fccb0d1a08bcd6b1351"
    is_production = Config.is_production()
    environment = os.getenv('APP_ENVIRONMENT')
    if is_production:
        send_email_to_notify_team_for_new_customer_ic_submission(client_record, template_id)
    else:
        print(f"Environment --> {environment}")

def send_verification_pending_alert_to_support_email(client_record_id):
    client_record = ClientRecord.query.get(client_record_id)
    template_id = "d-ab18486e33224be3b704c3e51579013e"
    is_production = Config.is_production()
    environment = os.getenv('APP_ENVIRONMENT')
    if is_production and client_record.verification_email_count < 20:
        client_record.verification_email_count = client_record.verification_email_count + 1
        db.session.commit()
        send_verification_pending_alert_email_to_support(client_record, template_id)
    else:
        print(f"Environment --> {environment}")

# def send_email_for_non_availability_of_ids(client_record_id):
#     client_record = ClientRecord.query.get(client_record_id)
#     template_id = "d-486e4ab4be404d59804e269a8b450b9a"
#     is_production = Config.is_production()
#     environment = os.getenv('APP_ENVIRONMENT')
#     documents = Document.query.filter_by(resource="ClientRecord", resource_id=client_record.id).all()
#     if is_production and (not documents):
#         send_email_for_non_availability_of_documents(client_record, template_id)
#         send_email_for_non_availability_of_documents_to_patient(client_record)
#     else:
#         print(f"Environment --> {environment}")

def send_email_verification_link_after_48_hours(client_record_id):
    client_record = ClientRecord.query.get(client_record_id)
    if client_record.verification_reminder:
        return "48-Hour Reminder is already sent."

    template_id = "d-3306d2baea9e43949167039384d7f033"
    is_production = Config.is_production()
    environment = os.getenv('APP_ENVIRONMENT')
    if is_production:
        client_record.id_verification_reminder_sent_at = datetime.utcnow()
        client_record.verification_reminder = True
        db.session.commit()
        stripe_link = f"{VERIFY_DOMAIN}/initiate/{client_record.id}"
        subject = "Reminder: Please Verify Your Identity"
        email = "48 Hour Reminder for Stripe Verifification Email"
        if stripe_link:
            send_identity_verification_link(client_record, template_id, stripe_link, subject, email)
    else:
        print(f"Environment --> {environment}")

def send_email_for_identity_verification_link(client_record_id):
    client_record = ClientRecord.query.get(client_record_id)
    template_id = "d-734ac4e0799a431484e77ebcff05e1cc"
    is_production = Config.is_production()
    environment = os.getenv('APP_ENVIRONMENT')
    if is_production:
        client_record.id_verification_reminder_sent_at = datetime.utcnow()
        db.session.commit()
        stripe_link = f"{VERIFY_DOMAIN}/initiate/{client_record.id}"
        subject = "Action Needed: Please Verify Your Identity"
        email = "Stripe Verifification Email"
        if stripe_link:
            send_identity_verification_link(client_record, template_id, stripe_link, subject, email)
    else:
        print(f"Environment --> {environment}")

def send_sms_and_email_for_order_creation(order_id):
    order = Order.query.get(order_id)

    if order.parent_order_id:
        return "Child order; SMS and email notifications are only sent to parent orders."

    is_production = Config.is_production()
    environment = os.getenv('APP_ENVIRONMENT')
    client_record = order.client_record
    to_number = add_country_code(client_record)
    from_number = TWILIO_PHONE_NUMBER

    if is_production:
        send_order_creation_sms(order, client_record, to_number, from_number)
        send_order_creation_email(order, client_record)
    else:
        print(f"Missing tracking number or invalid environment for order {order.id}")
        print(f"Environment --> {environment}")
