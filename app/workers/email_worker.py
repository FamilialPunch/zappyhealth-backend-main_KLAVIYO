from celery import shared_task
from app.services.sengrid_service import send_email, send_email_to_support
from app.helpers.email_and_sms_helper import create_email_log
from ..database import db
from app.models import Order, PbSession, ClientRecord, FormRequest, RenewalRequest
from datetime import datetime

@shared_task
def send_other_medication_email(session_id, medication, dose):
    template_id = "d-029efe31b28a4cc8a66cbffa387eaba7"
    session = PbSession.query.get(session_id)
    client_record = session.client_record
    placeholders = {
        "dose": dose,
        "email": client_record.email,
        "medication": medication,
        "patient_name": f"{client_record.first_name} {client_record.last_name}",
        "subject": f"Alert: Need to Handle Order for {medication}",
        "pb_link": f"https://my.practicebetter.io/#/p/clients/{client_record.id}",
        "admin_session_link": f"https://admin.zappyhealth.com/followups/ic/{session.id}",
        "admin_profile_link": f"https://admin.zappyhealth.com/customers/{client_record.id}",

    }
    print(placeholders)
    print(placeholders)
    print(placeholders)
    response_code = send_email_to_support(template_id, placeholders)
    if response_code == 202:
        session.other_medication_notification = True
        db.session.commit()
        print(f"Sent Other Medication email to: solution@zappyhealth.com")
        status = "Sent"
    else:
        session.other_medication_notification = False
        db.session.commit()
        print(f"Error in sending Other Medication email to support")
        status = "Failed"

    create_email_log(
        client_record.id,
        None,
        status,
        "Other Medication email",
        "Sendgrid - Other Medication email",
        None,
        template_id,
        body="sent using sendgrid template",
    )

@shared_task
def send_dose_discrepancy_email(client_record_id, placeholders):
    template_id = "d-636e0b5226744d93aeaa76ee22ded449"
    response_code = send_email_to_support(template_id, placeholders)

    if response_code == 202:
        print(f"Sent dose discrepancy email to: solution@zappyhealth.com")
        status = "Sent"
    else:
        print(f"Error in sending dose discrepancy email to support")
        status = "Failed"

    create_email_log(
        client_record_id,
        None,
        status,
        "Dose discrepancy email",
        "Sendgrid - Dose discrepancy email",
        None,
        template_id,
        body="sent using sendgrid template",
    )

@shared_task
def send_acknowledgement_and_guidance_email(
    client_record_id, client_email, placeholders
):
    # required placeholders => {'first_name': 'John'}

    template_id = "d-58b9c2bdc33347d9b7d9715bdb236eb4"
    response_code = send_email(client_email, template_id, placeholders)

    if response_code == 202:
        print(f"Welcome email sent to user: {client_email}")
        status = "Sent"
    else:
        print(f"Error in sending welcome email to user: {client_email}")
        status = "Failed"

    # order_id, client_record_id, template_id, body, name, status, meta_data
    create_email_log(
        client_record_id,
        None,
        status,
        "Welcome email",
        "Sendgrid - Invoice email",
        None,
        template_id,
        body="sent using sendgrid template",
    )

@shared_task
def send_password_reset_email(client_record_id, client_email, placeholders):
    template_id = "d-b9c421175e064f06bcb91685ddb71c75"
    response_code = send_email(client_email, template_id, placeholders)

    if response_code == 202:
        print(f"Token Sent Successfully: {client_email}")
        status = "Sent"
    else:
        print(f"Error in sending token email to user: {client_email}")
        status = "Failed"

    create_email_log(
        client_record_id,
        None,
        status,
        "Password reset email",
        "Sendgrid - Password reset email",
        None,
        template_id,
        body="sent using sendgrid template",
    )

@shared_task
def send_tracking_number_email(client_record_id, client_email, placeholders, order_id):
    template_id = "d-6a96d57a55234dfd8165b413b1d5aa4f"
    response_code = send_email(client_email, template_id, placeholders)

    if response_code == 202:
        print(f"Tracking number email to user: {client_email}")
        status = "Sent"
        order = Order.query.get(order_id)
        order.order_tracking_email_sent = True
        db.session.commit()

    else:
        print(f"Error in sending tracking number email to user: {client_email}")
        status = "Failed"

    create_email_log(
        client_record_id,
        None,
        status,
        "Tracking number email",
        "Sendgrid - Tracking number email",
        None,
        template_id,
        body="sent using sendgrid template",
    )

@shared_task
def send_renewal_request_invoice_email(renewal_request_id, email_amount, invoice_data):
    from app.services import send_invoice

    renewal_request = RenewalRequest.query.get(renewal_request_id)
    client_record = renewal_request.client_record
    medication = renewal_request.package.medication
    new_invoice_id = invoice_data.get('id')
    send_invoice(new_invoice_id)
    email_placeholders = {
        "first_name": client_record.first_name,
        "medication_name": medication,
        "plan_duration": 1,
        "order_details": f"1 order of {medication}",
        "invoice_date": datetime.utcnow().strftime('%d %b, %Y'),
        "total_amount": email_amount,
        "invoice_number": invoice_data.get('invoiceNumber', 'N/A'),
        "payment_link": f"https://my.practicebetter.io/#/u/invoices/{new_invoice_id}/pay",
        # "session_note_link": f"https://my.practicebetter.io/#/u/notes/{form_request.session_note_id}/view"
    }
    template_id = "d-21a06e0972f14d3f85db2cb500c735c2"
    response_code = send_email(client_record.email, template_id, email_placeholders)
    if response_code == 202:
        print(f"Invoice email sent to user: {client_record.email}")
        status = "Sent"
    else:
        print(f"Error in sending invoice email to user: {client_record.email}")
        status = "Failed"

    create_email_log(
        client_record.id,
        None,
        status,
        "Invoice email",
        "Sendgrid - Invoice email",
        None,
        template_id,
        body="sent using sendgrid template",
    )

@shared_task
def send_manual_invoice_email(client_record_id, medication, email_amount, invoice_data):
    from app.services import send_invoice
    client_record = ClientRecord.query.get(client_record_id)
    new_invoice_id = invoice_data.get('id')
    send_invoice(new_invoice_id)
    email_placeholders = {
        "first_name": client_record.first_name,
        "last_name": client_record.last_name,
        "medication_name": medication,
        "plan_duration": 1,
        "order_details": f"1 order of {medication}",
        "invoice_date": datetime.utcnow().strftime('%d %b, %Y'),
        "total_amount": email_amount,
        "invoice_number": invoice_data.get('invoiceNumber', 'N/A'),
        "payment_link": f"https://my.practicebetter.io/#/u/invoices/{new_invoice_id}/pay",
    }
    template_id = "d-822459931e8e4f2db67e9e1f7f2f2b7c"
    response_code = send_email(client_record.email, template_id, email_placeholders)
    if response_code == 202:
        print(f"Invoice email sent to user: {client_record.email}")
        status = "Sent"
    else:
        print(f"Error in sending invoice email to user: {client_record.email}")
        status = "Failed"

    create_email_log(
        client_record.id,
        None,
        status,
        "Manual Invoice email",
        "Sendgrid - Invoice email",
        None,
        template_id,
        body="sent using sendgrid template",
    )

@shared_task
def send_invoice_email(form_request_id, pharmacy, total_amount, invoice_data, data, email_amount):
    from app.helpers.practice_better_helper import generate_email_invoice_summary
    from app.services import send_invoice

    form_request = FormRequest.query.get(form_request_id)
    new_invoice_id = invoice_data.get('id')
    email_invoice_summary = generate_email_invoice_summary(form_request, pharmacy)
    send_invoice(new_invoice_id)
    email_placeholders = {
        "first_name": form_request.client_record.first_name,
        "medication_name": form_request.medication,
        "plan_duration": form_request.package.plan,
        "order_details": email_invoice_summary,
        "invoice_date": datetime.utcnow().strftime('%d %b, %Y'),
        "total_amount": total_amount,
        "invoice_number": invoice_data.get('invoiceNumber', 'N/A'),
        "payment_link": f"https://my.practicebetter.io/#/u/invoices/{new_invoice_id}/pay",
        "discount_code": data.get('code'),
        "discount_amount": data.get('amount'),
        "discounted_amount": email_amount,
        "session_note_link": f"https://my.practicebetter.io/#/u/notes/{form_request.session_note_id}/view"
    }
    # template_id = "d-9307321cbef742d193964f808584bc06"
    template_id = "d-21a06e0972f14d3f85db2cb500c735c2"
    response_code = send_email(form_request.client_record.email, template_id, email_placeholders)
    if response_code == 202:
        print(f"Invoice email sent to user: {form_request.client_record.email}")
        status = "Sent"
    else:
        print(f"Error in sending invoice email to user: {form_request.client_record.email}")
        status = "Failed"

    create_email_log(
        form_request.client_record.id,
        None,
        status,
        "Invoice email",
        "Sendgrid - Invoice email",
        None,
        template_id,
        body="sent using sendgrid template",
    )


@shared_task
def send_payment_receipt_email(client_record_id, client_email, placeholders):
    # required placeholders => {'first_name': 'John', 'invoice_number': 'Inv23', 'plan_duration': 2, 'medication_name': 'Med123', 'order_details': 'ord1', 'total_amount': 50, 'payment_date': 'Dec 20th, 2024'}
    template_id = "d-e634f62a05a747fcab8974c547ef6de6"
    response_code = send_email(client_email, template_id, placeholders)

    if response_code == 202:
        print(f"Payment receipt email sent to user: {client_email}")
        status = "Sent"
    else:
        print(f"Error in sending payment receipt email to user: {client_email}")
        status = "Failed"

    create_email_log(
        client_record_id,
        None,
        status,
        "Payment Receipt email",
        "Sendgrid - Payment Receipt email",
        None,
        template_id,
        body="sent using sendgrid template",
    )