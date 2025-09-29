import os
import time
from app.database import db
from celery import shared_task
from config import Config

from app.services import (
    add_country_code,
    get_form_request
)
from datetime import datetime, timedelta
from dotenv import load_dotenv
load_dotenv()

from app.models import VirtualFollowUp, PbSession
from app.helpers.email_and_sms_helper import (
    follow_up_form_reminder_sms_helper,
    send_upcoming_session_sms_helper,
    follow_up_form_create_sms_helper,
    monthly_questionnaire_reminder_emails_helper
)

TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")

@shared_task
def follow_up_form_created(form_id):
    form = VirtualFollowUp.query.get(form_id)

    if form.form_created_sms_sent:
        print(f"Form created SMS already sent for form {form_id}")
        return

    is_production = Config.is_production()
    environment = os.getenv('APP_ENVIRONMENT')
    client_record = form.client_record
    to_number = add_country_code(client_record)
    from_number = TWILIO_PHONE_NUMBER
    form_link = f"https://my.practicebetter.io/#/u/forms/{form.form_request_id}/complete"

    status, form_data = get_form_request(form.form_request_id)
    if status and form_data.get("completed"):
        print(f"Form is already completed {form_id}")
        return

    if Config.is_production() and form.form_request_id and (not form.completed_at):
        follow_up_form_create_sms_helper(client_record, to_number, from_number, form_link)
        form.form_created_sms_sent = True
        form.form_created_sms_sent_at = datetime.utcnow()
        db.session.commit()

        ## Send email
        template_id = "d-42bff5c1b9f745d3b1b082ee7d1fd505"
        monthly_questionnaire_reminder_emails_helper(client_record, form_link, template_id)
    else:
        print(f"Missing Client Record or invalid environment for client {form.client_record}")


@shared_task
def send_upcoming_and_reminder_email_and_sms():
    send_upcoming_session_emails_and_sms()
    check_and_send_followup_reminders()


def send_upcoming_session_emails_and_sms():
    now = datetime.utcnow()
    next_24h = now + timedelta(hours=24)
    sessions = (
        PbSession.query
        .filter(
            PbSession.session_date >= now,
            PbSession.session_date <= next_24h,
            PbSession.cancelled == False,
            PbSession.session_reminder.is_(False)
        )
        .all()
    )

    count = 0
    for index, session in enumerate(sessions):
        print(f"INDEX --> {index}")
        if session.virtual_follow_up and session.virtual_follow_up.form_request_id:
            form_id = session.virtual_follow_up.form_request_id
            status, form_data = get_form_request(form_id)
            if status and form_data.get("completed"):
                print(f"Form is already completed {form_id}")
                continue

            count = count + 1
            print(f"Sending upcoming session reminder for session {session.id}")
            send_upcoming_session_sms(session.id, form_id)


def send_upcoming_session_sms(session_id, form_id):
    session = PbSession.query.get(session_id)
    if session.session_reminder:
        print(f"Form reminder SMS already sent for form {form_id}")
        return
    is_production = Config.is_production()
    environment = os.getenv('APP_ENVIRONMENT')
    client_record = session.client_record
    print(client_record.email, client_record.mobile_phone)
    to_number = add_country_code(client_record)
    from_number = TWILIO_PHONE_NUMBER
    form_link = f"https://my.practicebetter.io/#/u/forms/{form_id}/complete"
    if Config.is_production():
        send_upcoming_session_sms_helper(client_record, to_number, from_number, form_link)
        session.session_reminder = True
        session.session_reminder_sent_at = datetime.utcnow()
        db.session.commit()

        ## Send email
        template_id = "d-09d724a316aa4df7aed0a7d23855e03f"
        monthly_questionnaire_reminder_emails_helper(client_record, form_link, template_id)
    else:
        print(f"Missing Client Record or invalid environment for client {session.client_record}")

def check_and_send_followup_reminders():
    now = datetime.utcnow()
    cutoff = now - timedelta(days=30)
    forms = (
        VirtualFollowUp.query
        .filter(
            VirtualFollowUp.created_at >= cutoff,          # last 30 days
            VirtualFollowUp.completed_at.is_(None),        # not completed
            VirtualFollowUp.form_request_id.isnot(None),   # has form_request_id
            VirtualFollowUp.form_reminder_sms_sent.is_(False)  # reminder not sent yet
        )
        .all()
    )

    count = 0
    for form in forms:
        days_since_created = (now - form.created_at).days
        print("Created since -->", days_since_created)
        if days_since_created >= 5:
            status, form_data = get_form_request(form.form_request_id)
            if status and form_data.get("completed"):
                print(f"Form is already completed {form.id}")
                continue

            print(f"Sending reminder for form {form.id}, created {days_since_created} days ago")
            count = count + 1
            follow_up_form_reminder_sms(form.id)

def follow_up_form_reminder_sms(form_id):
    form = VirtualFollowUp.query.get(form_id)
    if form.form_reminder_sms_sent:
        print(f"Form reminder SMS already sent for form {form_id}")
        return
    is_production = Config.is_production()
    environment = os.getenv('APP_ENVIRONMENT')
    client_record = form.client_record
    print(client_record.email, client_record.mobile_phone)
    to_number = add_country_code(client_record)
    from_number = TWILIO_PHONE_NUMBER
    form_link = f"https://my.practicebetter.io/#/u/forms/{form.form_request_id}/complete"
    if Config.is_production() and form.form_request_id and (not form.completed_at):
        follow_up_form_reminder_sms_helper(client_record, to_number, from_number, form_link)
        form.form_reminder_sms_sent = True
        form.form_reminder_sms_sent_at = datetime.utcnow()
        db.session.commit()

        ## Send email
        template_id = "d-a8f52b05ed77486a9fc7d1dcce481c92"
        monthly_questionnaire_reminder_emails_helper(client_record, form_link, template_id)
    else:
        print(f"Missing Client Record or invalid environment for client {form.client_record}")
