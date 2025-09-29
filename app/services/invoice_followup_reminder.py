import os
from ..database import db
from datetime import datetime, timedelta
from sqlalchemy import and_

from app.models import PbInvoice
from app.services.sengrid_service import send_email
from app.helpers.email_and_sms_helper import create_email_log
from app.services import check_if_invoice_is_unpaid_on_pb

REMINDER_DAYS = [3, 7, 14, 30]

REMINDER_SUBJECTS = {
    3: "Friendly Reminder: Invoice #{invoice_number} Still Pending",
    7: "Reminder: Please Complete Invoice #{invoice_number}",
    14: "Action Needed: Invoice #{invoice_number} is 14 Days Past Due",
    30: "Final Notice: Overdue Invoice #{invoice_number} – Action Required",
}

REMINDER_TEMPLATES = {
    3: "d-0796317bda784da8bf022aa1628ef25f", ## Your Medication Plan Is Ready
    7: "d-e237bc9cf17f446eb575cb2c21783861", ## Your Prescription is Waiting
    14: "d-9b4304fb8d104204a98d28ee91d723f6", ## Your Care Plan Is Ready to Activate
    30: "d-034fe4c35e0249d5a6ef33676bf17e63", ## Your Care Option Is Still Available
}

today = datetime.utcnow().date()
thirty_days_ago = today - timedelta(days=30)

def send_invoice_reminders():
    invoices = PbInvoice.query.filter(
        and_(
            PbInvoice.status == "unpaid",
            PbInvoice.date_created.isnot(None),
            PbInvoice.date_created >= thirty_days_ago,
        )
    ).all()
    for invoice in invoices:
        client_record = invoice.client_record
        if client_record and client_record.followup_email_enabled:
            print(client_record)
            trigger_reminder(invoice)
        else:
            print(f"Skipping reminder: follow-up disabled for client {client_record.id if client_record else 'N/A'}")

def trigger_reminder(invoice):
    created_date = invoice.date_created.date()
    days_since = (today - created_date).days
    print(days_since)
    if days_since in REMINDER_DAYS:
        metadata = invoice.reminder_metadata or {}
        if metadata.get(str(days_since)):
            print(f"Reminder for day {days_since} already sent for invoice {invoice.id}")
            return
        email = invoice.client_record.email
        first_name = invoice.client_record.first_name
        last_name = invoice.client_record.last_name
        template_id = REMINDER_TEMPLATES.get(days_since)

        subject_template = REMINDER_SUBJECTS.get(days_since, "Invoice Reminder")
        subject = subject_template.format(invoice_number=invoice.invoice_number)
        metadata = invoice.pb_invoice_metadata or {}
        amount_due_cents = metadata.get("amountDue", {}).get("amount")  # could be None
        due_amount = (amount_due_cents / 100) if amount_due_cents is not None else None
        formatted_due_amount = f"{due_amount:g}" if due_amount is not None else ""
        placeholders = {
            "subject": subject,
            "first_name": first_name,
            "last_name": last_name,
            "invoice_number": invoice.invoice_number,
            "invoice_id": invoice.pb_invoice_id,
            "payment_link": f"https://my.practicebetter.io/#/u/invoices/{invoice.pb_invoice_id}/pay",
            "due_amount": formatted_due_amount,
        }
        print(f"Sending {days_since}-day reminder for invoice {invoice.id} to {email}")
        status = check_if_invoice_is_unpaid_on_pb(invoice.pb_invoice_id)
        if status:
            status_code = send_email(email, template_id, placeholders)
            email_status = "Sent" if status_code == 202 else "Failed"
            create_email_log(
                invoice.client_record_id,
                None,
                email_status,
                f"{days_since}-Day Reminder",
                "Invoice unpaid reminder email",
                None,
                template_id,
                body=f"Reiminder Sent using sendgrid dynamic template. ID --> {template_id}"
            )
            if email_status == "Sent":
                metadata[str(days_since)] = True
                invoice.reminder_metadata = metadata
                db.session.commit()
        else:
            print(f"https://my.practicebetter.io/#/p/clients/{invoice.client_record_id}/billing/{invoice.pb_invoice_id}/view")
            print("Checked live on PB and found invoice is paid.")
    else:
        print(days_since)
