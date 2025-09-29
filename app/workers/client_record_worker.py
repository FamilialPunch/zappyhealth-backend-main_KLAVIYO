from celery import shared_task
from app.models import ClientRecord
from config import Config
from app.services import (
    update_ghl_tags,
    fetch_and_update_contact_id_by_email,
    send_email_for_identity_verification_link,
    send_email_verification_link_after_48_hours,
	send_sms_and_email_for_identity_verification_link,
    sent_email_to_notify_support_team_for_new_customer,
    get_client_details_sheet,
    send_sms_first_welcome_message
)
from ..database import db
from datetime import datetime, timedelta
import time

@shared_task
def update_sheet_for_client_details(email, data_dict):
    worksheet, headers = get_client_details_sheet()
    email_cells = worksheet.findall(email)
    if not email_cells:
        print(f"Email {email} not found in the sheet.")
        return
    for email_cell in email_cells:
        row = email_cell.row
        current_row = worksheet.row_values(row)
        max_cols = max(len(current_row), len(headers))
        updated_row = [''] * max_cols

        for idx, val in enumerate(current_row):
            updated_row[idx] = val

        for column_header, value in data_dict.items():
            if column_header in headers:
                col_index = headers.index(column_header)
                updated_row[col_index] = value
            else:
                print(f"Column header '{column_header}' not found in the sheet.")
        worksheet.update(f"A{row}:{chr(65 + len(updated_row) - 1)}{row}", [updated_row])
        print(f"Updated row {row} for {email} with data: {data_dict}")

@shared_task
def update_ghl_customer_tag_job(client_record_id, tag_names, action):
    if Config.is_production():
        try:
            client_record = ClientRecord.query.get(client_record_id)
            contact_id = fetch_and_update_contact_id_by_email(client_record.email)
            update_ghl_tags(contact_id, tag_names, action)
            print("GHL tag updated successfully.")
        except Exception as e:
            print(f"Error update ghl tag: {e}")
            raise

@shared_task
def send_new_sign_email_to_support(client_record_id):
    if Config.is_production():
        try:
            sent_email_to_notify_support_team_for_new_customer(client_record_id)
            print("Email send to support successfully for new client_record")
        except Exception as e:
            print(f"Error While Sending email to support: {e}")
            raise

@shared_task
def send_email_sms_for_identity_verification_link(id):
    time.sleep(5)
    client_record = ClientRecord.query.get(id)

    if not Config.is_production():
        return "Only execute in production environment..."

    if client_record.stripe_verification:
        return "ClientRecord is already verified"

    send_sms_first_welcome_message(client_record.id)
    send_sms_and_email_for_identity_verification_link(client_record.id)

@shared_task
def send_emails_for_identity_verification_link(id):
    client_record = ClientRecord.query.get(id)

    if not Config.is_production():
        return "Only execute in production environment..."

    if client_record.stripe_verification or client_record.id_uploaded:
        return "ClientRecord is already verified"

    if not client_record.verification_reminder:
        send_email_for_identity_verification_link_after_48_hours.apply_async(args=[client_record.id], countdown=48*3600)
    send_email_for_identity_verification_link(client_record.id)

@shared_task
def send_email_for_identity_verification_link_after_48_hours(id):
    client_record = ClientRecord.query.get(id)

    if not Config.is_production():
        return "Only execute in production environment..."

    if client_record.stripe_verification or client_record.id_uploaded:
        return "ClientRecord is already verified"

    if not client_record.verification_reminder:
        send_email_verification_link_after_48_hours(client_record.id)
