import os
import io
import csv
from sqlalchemy import and_, or_, desc
from datetime import datetime, time, timedelta
from dotenv import load_dotenv
load_dotenv()

from app.database import db
from app.services import send_sms
from app.helpers.logs_helper import (
    create_sms_log,
    create_email_log
)
from app.models import (
    VirtualFollowUp,
    ClientRecord,
    FormRequest,
    PbSession,
    PbInvoice,
    Order,
    Tag,
    PR_FORMS
)


def send_strip_verfication_link(client_record):
    from app.services.sengrid_service import send_email
    try:
        subject = "No Documents Uploaded by Patient"
        email = "No Documents Uploaded"
        template_id = "d-9c95ad5c9f2241a39d8393bcc4de1d17"

        placeholders = {
            "patient_name": client_record.first_name,
            "patient_email": client_record.email,
            "registration_link": "https://zappyhealth.com/thank-you/"
        }
        response_code = send_email(client_record.email, template_id, placeholders)
        if response_code == 202:
            print(f"No Documents Uploaded email is sent: {client_record.email}")
            status = "Sent"
        else:
            print(f"Error in no verification uploaded email to user: {client_record.email}")
            status = "Failed"

        create_email_log(
            client_record.id,
            None,
            status,
            email,
            subject,
            None,
            template_id,
            body="Sent using sendgrid template",
        )
    except Exception as e:
        create_email_log(client_record.id, None, 'Failed', email, None, None, template_id)
        print(f"Error sending email for no stripe verification email: {e}")

def get_refund_date(payment_history):
    for payment in payment_history:
        if payment.get('refunded') and 'refunds' in payment:
            latest_refund = payment['refunds'][-1]
            refund_date_str = latest_refund.get('dateCreated')
            if refund_date_str:
                return refund_date_str
    return None

def get_tags(tag_ids):
    tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    return [tag.to_dict()['name'] for tag in tags]

def invoice_paid_but_no_order():
    from app.services.sengrid_service import send_email_with_attachment
    from app.workers.jobs.practice_better_job import get_paid_invoice_date_amount
    lst = []
    two_months_ago = datetime.today() - timedelta(days=60)
    seven_days_ago = datetime.today() - timedelta(days=3)
    invoices = PbInvoice.query.filter(
        PbInvoice.date_created >= two_months_ago,
        PbInvoice.date_created < seven_days_ago,
        PbInvoice.status == "paid"
    ).all()
    for invoice in invoices:
        client_record = invoice.client_record
        if not client_record or client_record.id == "6662b77639380a84857ab759":
            print(f"Skipping test account -- Prince")
            continue
        order = Order.query.filter(
            Order.client_record_id == client_record.id,
            Order.created_at >= invoice.date_created
        ).first()
        if not order:
            lastest_order = Order.query.filter(
                Order.client_record_id == client_record.id,
            ).order_by(Order.created_at.desc()).first()
            lastest_session = PbSession.query.filter(
                PbSession.client_record_id == client_record.id,
                PbSession.session_date >= datetime.utcnow()
            ).order_by(PbSession.session_date.asc()).first()
            paid_invoice_count = PbInvoice.query.filter(
                PbInvoice.client_record_id == client_record.id,
                PbInvoice.status == 'paid'
            ).count()
            lastest_virtual_form = VirtualFollowUp.query.filter(
                VirtualFollowUp.client_record_id == client_record.id
            ).order_by(VirtualFollowUp.created_at.desc()).first()
            paid_count = "YES" if paid_invoice_count == 1 else "NO"
            refund = get_refund_date(invoice.pb_invoice_metadata.get('paymentHistory', [])),
            names = get_tags(client_record.related_tags)
            if refund[0]:
                refund = refund[0]
            else:
                refund = ''
            if "Sts_cancelled" in names:
                print(f"Skipping Sts_cancelled account -- {client_record.first_name}")
                continue
            payment_date, amount, created_at = get_paid_invoice_date_amount(invoice.pb_invoice_metadata)
            lst.append({
                "Patient Name": f"{client_record.first_name} {client_record.last_name}",
                "First Payment": paid_count,
                "Pb Link": f"https://my.practicebetter.io/#/p/clients/{client_record.id}",
                "Pb Invoice Link": f"https://my.practicebetter.io/#/p/clients/{client_record.id}/billing/{invoice.pb_invoice_id}/view",
                "Email": client_record.email,
                "Medication": lastest_order.medication if lastest_order else "NA",
                "Invoice Created At": created_at,
                "Latest Form Status": "Completed" if lastest_virtual_form and lastest_virtual_form.completed else "Incomplete",
                "Payment Date": payment_date,
                "Amount Paid": amount,
                "Refund Date": refund,
                "Future Session Date": lastest_session.session_date.strftime("%m/%d/%Y") if lastest_session else "NA",
                "Last Order Date": lastest_order.order_date.strftime("%m/%d/%Y") if lastest_order else "NA",
                "ID Uploaded": "YES" if client_record.id_uploaded == True else "NO"
            })

    lst1 = []
    session_orders = PbSession.query.join(
        PbSession.virtual_follow_up
    ).join(
        PbSession.pb_invoice
    ).filter(
        and_(
            PbSession.virtual_follow_up != None,
            PbSession.session_date>=two_months_ago,
            PbSession.pb_invoice != None,
            VirtualFollowUp.order_date == None ,
            PbInvoice.status == "paid",
            VirtualFollowUp.status == 'Reviewed'
        )
    ).all()
    for session_order in session_orders:
        client_record = session_order.client_record
        if client_record.id == "6662b77639380a84857ab759":
            print(f"Skipping test account -- {client_record.first_name}")
            continue
        names = get_tags(client_record.related_tags)
        if "Sts_cancelled" in names:
            print(f"Skipping Sts_cancelled account -- {client_record.first_name}")
            continue

        lastest_order = Order.query.filter(
                Order.client_record_id == client_record.id,
            ).order_by(Order.created_at.desc()).first()
        invoice = session_order.pb_invoice
        payment_date, amount, created_at = get_paid_invoice_date_amount(invoice.pb_invoice_metadata)

        lst1.append({
            "Patient Name": f"{client_record.first_name} {client_record.last_name}",
            "Email": client_record.email,
            "Last Order Date": lastest_order.order_date.strftime("%m/%d/%Y") if lastest_order else "NA",
            "Last Invoice Paid Amount": amount,
            "Payment Date": payment_date,
            "Admin Portal link": f"https://admin.zappyhealth.com/customers/{client_record.id}/forms",
            "Admin Portal VF link": f"https://admin.zappyhealth.com/customers/{client_record.id}/forms/followups/vf/{session_order.id}",
            "Pb Link": f"https://my.practicebetter.io/#/p/clients/{client_record.id}",
            "Pb Invoice Link": f"https://my.practicebetter.io/#/p/clients/{client_record.id}/billing/{invoice.pb_invoice_id}/view"
        })


    today = datetime.utcnow().date()
    yesterday = today - timedelta(days=1)

    start_date = datetime.combine(yesterday, datetime.min.time())  # start of yesterday
    end_date = datetime.combine(today, datetime.max.time())        # end of today

    form_requests = (
        FormRequest.query.filter(
            or_(
                and_(FormRequest.created_at >= start_date, FormRequest.created_at <= end_date),
                and_(FormRequest.completed_at >= start_date, FormRequest.completed_at <= end_date),
            )
        )
        .order_by(desc(FormRequest.completed_at))
        .all()
    )

    lst2 = []
    for index, form_request in enumerate(form_requests):
        print(f"INDEX --> {index}")
        client_record = ClientRecord.query.get(form_request.client_record_id)
        if not client_record:
            continue
        tags = get_tags(client_record.related_tags)
        cancelled = "NO"
        if "Cancelled_Client" in tags or "Sts_cancelled" in tags:
            print("SKIPP Cancelled_Client")
            cancelled = "YES"
        lst2.append({
            "PB ID": client_record.id,
            "First Name": client_record.first_name,
            "Last Name": client_record.last_name,
            "Client Cancelled": cancelled,
            "Email": client_record.email,
            "Service": form_request.service,
            "Preferred Medication": form_request.preferred_medications,
            "Form Name": PR_FORMS.get(form_request.form_id, {}).get('original_name'),
            "Status": form_request.status,
            "Insurance": form_request.insurance,
            "Created At": form_request.created_at.strftime("%m/%d/%Y") if form_request.created_at else None,
            "Completed At": form_request.completed_at.strftime("%m/%d/%Y") if form_request.completed_at else None,
            "Reviewed At": form_request.reviewed_at.strftime("%m/%d/%Y") if form_request.reviewed_at else None,
            "Admin Link": f"https://admin.zappyhealth.com/customers/{client_record.id}",
        })

    if lst or lst1 or lst2:
        csv_file = io.StringIO()
        if lst:
            writer = csv.DictWriter(csv_file, fieldnames=list(lst[0].keys()))
            writer.writeheader()
            writer.writerows(lst)
        csv_file.seek(0)

        csv_file1 = io.StringIO()
        if lst1:
            writer1 = csv.DictWriter(csv_file1, fieldnames=list(lst1[0].keys()))
            writer1.writeheader()
            writer1.writerows(lst1)
        csv_file1.seek(0)

        csv_file2 = io.StringIO()
        if lst2:
            writer2 = csv.DictWriter(csv_file2, fieldnames=list(lst2[0].keys()))
            writer2.writeheader()
            writer2.writerows(lst2)
        csv_file2.seek(0)

        send_email_with_attachment(csv_file.getvalue(), csv_file1.getvalue(), csv_file2.getvalue())

def monthly_questionnaire_reminder_emails_helper(client_record, form_link, template_id):
    from app.services.sengrid_service import send_email
    try:
        subject = "Monthly questionnaire reminder emails"
        email = "Monthly questionnaire"
        placeholders = {"first_name": client_record.first_name, "form_link": form_link}
        response_code = send_email(client_record.email, template_id, placeholders)
        if response_code == 202:
            print(f"Monthly questionnaire reminder email is sent: {client_record.email}")
            status = "Sent"
        else:
            print(f"Error in sending monthly questionnaire reminder email to user: {client_record.email}")
            status = "Failed"

        create_email_log(
            client_record.id,
            None,
            status,
            email,
            subject,
            None,
            template_id,
            body="Sent using sendgrid template",
        )
    except Exception as e:
        create_email_log(client_record.id, None, 'Failed', email, None, order.id, template_id)
        print(f"Error sending monthly questionnaire {order.id}: {e}")

def send_email_for_non_availability_of_documents_to_patient(client_record):
    from app.services.sengrid_service import send_email
    try:
        subject = "No Documents Uploaded by Patient"
        email = "No Documents Uploaded"
        template_id = "d-9c95ad5c9f2241a39d8393bcc4de1d17"

        placeholders = {
            "patient_name": client_record.first_name,
            "patient_email": client_record.email,
            "registration_link": "https://zappyhealth.com/thank-you/"
        }
        response_code = send_email(client_record.email, template_id, placeholders)
        if response_code == 202:
            print(f"No Documents Uploaded email is sent: {client_record.email}")
            status = "Sent"
        else:
            print(f"Error in no documents uploaded email to user: {client_record.email}")
            status = "Failed"

        create_email_log(
            client_record.id,
            None,
            status,
            email,
            subject,
            None,
            template_id,
            body="Sent using sendgrid template",
        )
    except Exception as e:
        create_email_log(client_record.id, None, 'Failed', email, None, None, template_id)
        print(f"Error sending email for no documents uploaded email: {e}")

def send_identity_verification_link_to_support(client_record, template_id, stripe_link, subject, email):
    from app.services.sengrid_service import send_email_to_support
    try:
        placeholders = {
            "first_name": client_record.first_name,
            "verification_link": stripe_link
        }
        response_code = send_email_to_support(template_id, placeholders)
        if response_code == 202:
            status = "Sent"
        else:
            status = "Failed"
        create_email_log(
            client_record.id,
            None,
            status,
            email,
            subject,
            None,
            template_id,
            body="Sent using sendgrid template",
        )
    except Exception as e:
        create_email_log(client_record.id, None, 'Failed', email, subject, None, template_id)

def send_identity_verification_link(client_record, template_id, stripe_link, subject, email):
    from app.services.sengrid_service import send_email
    try:
        placeholders = {
            "first_name": client_record.first_name,
            "verification_link": stripe_link
        }
        response_code = send_email(client_record.email, template_id, placeholders)
        if response_code == 202:
            status = "Sent"
        else:
            status = "Failed"
        create_email_log(
            client_record.id,
            None,
            status,
            email,
            subject,
            None,
            template_id,
            body="Sent using sendgrid template",
        )
    except Exception as e:
        create_email_log(client_record.id, None, 'Failed', email, subject, None, template_id)

def send_email_for_non_availability_of_documents(client_record, template_id):
    from app.services.sengrid_service import send_email_to_support
    try:
        subject = "No Documents Uploaded by Patient"
        email = "No Documents Uploaded"
        placeholders = {
            "full_name": f"{client_record.first_name} {client_record.last_name}",
            "patient_email": client_record.email,
            "pb_link": f"https://my.practicebetter.io/#/p/clients/{client_record.id}",
            "admin_link": f"https://admin.zappyhealth.com/customers/{client_record.id}",
        }
        response_code = send_email_to_support(template_id, placeholders)
        if response_code == 202:
            print(f"No Documents Uploaded email is sent: {client_record.email}")
            status = "Sent"
        else:
            print(f"Error in sending no documents uploaded email to user: {client_record.email}")
            status = "Failed"

        create_email_log(
            client_record.id,
            None,
            status,
            email,
            subject,
            None,
            template_id,
            body="Sent using sendgrid template",
        )
    except Exception as e:
        create_email_log(client_record.id, None, 'Failed', email, None, None, template_id)
        print(f"Error sending no documents uploaded for order: {e}")

def send_verification_pending_alert_email_to_support(client_record, template_id):
    from app.services.sengrid_service import send_email_to_support
    try:
        subject = "Alert for Incomplete verification to support"
        email = f"Support Order Alert - Incomplete verification"
        placeholders = {
            "full_name": f"{client_record.first_name} {client_record.last_name}",
            "patient_email": client_record.email,
            "pb_link": f"https://my.practicebetter.io/#/p/clients/{client_record.id}",
            "admin_link": f"https://admin.zappyhealth.com/customers/{client_record.id}",
            "order_creation_tried_at": datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
        }
        response_code = send_email_to_support(template_id, placeholders)
        if response_code == 202:
            status = "Sent"
        else:
            status = "Failed"
        create_email_log(
            client_record.id,
            None,
            status,
            email,
            subject,
            None,
            template_id,
            body="Sent using sendgrid template",
        )
    except Exception as e:
        create_email_log(client_record.id, None, 'Failed', email, None, None, template_id)
        print(f"Support Order Alert - Incomplete verification {e}")

def send_email_for_blacklisted_patient(client_record, template_id):
    from app.services.sengrid_service import send_email_to_support
    try:
        subject = "Urgent: Blacklisted Patient Attempted to Place an Order"
        email = f"A blacklisted patient {client_record.first_name} has attempted to order. Please double-check the transaction."
        placeholders = {
            "full_name": f"{client_record.first_name} {client_record.last_name}",
            "patient_email": client_record.email,
            "pb_link": f"https://my.practicebetter.io/#/p/clients/{client_record.id}",
            "admin_link": f"https://admin.zappyhealth.com/customers/{client_record.id}",
        }
        response_code = send_email_to_support(template_id, placeholders)
        if response_code == 202:
            print(f"Blacklisted Patient Attempted to Place an Order send to support: {client_record.email}")
            status = "Sent"
        else:
            print(f"Error in sending Blacklisted Patient Attempted to Place an Order to support : {client_record.email}")
            status = "Failed"

        create_email_log(
            client_record.id,
            None,
            status,
            email,
            subject,
            None,
            template_id,
            body="Sent using sendgrid template",
        )
    except Exception as e:
        create_email_log(client_record.id, None, 'Failed', email, None, None, template_id)
        print(f"Error sending  Blacklisted Patient Attempted: {e}")

def send_email_to_notify_team_for_new_customer_ic_submission(client_record, template_id):
    from app.services.sengrid_service import send_email_to_support

    try:
        subject = f"Action Required: New Client Alert for {client_record.first_name} {client_record.last_name}"
        email = "New Client is signed in into system and submitted IC form"
        placeholders = {
            "full_name": f"{client_record.first_name} {client_record.last_name}",
            "patient_email": client_record.email,
            "pb_link": f"https://my.practicebetter.io/#/p/clients/{client_record.id}",
            "admin_link": f"https://admin.zappyhealth.com/customers/{client_record.id}",
            "subject": subject
        }
        response_code = send_email_to_support(template_id, placeholders)
        if response_code == 202:
            print(f"New Client Signed Up email is sent to customer service: {client_record.email}")
            status = "Sent"
        else:
            print(f"Error in sending New Client Signed Up email is sent to customer service: {client_record.email}")
            status = "Failed"

        create_email_log(
            client_record.id,
            None,
            status,
            email,
            subject,
            None,
            template_id,
            body="Sent using sendgrid template",
        )
    except Exception as e:
        create_email_log(client_record.id, None, 'Failed', email, None, None, template_id)
        print(f"Error sending New Client Signed Up: {e}")

def send_email_to_support_for_duplicate_order_to_pharmacy(order):
    from app.services.sengrid_service import send_email_to_support
    try:
        subject = "Duplicate order email send to support"
        email = "Duplicate order email"
        template_id = "d-0bbd085308214bed8b192c9413abe08a"
        client_record = order.client_record
        sended_by = order.sended_to_pharmacy_by_user
        placeholders = {
            "sended_by": f"{sended_by.first_name} {sended_by.last_name}",
            "sended_at": order.sended_to_pharmacy_at.strftime('%Y-%m-%dT%H:%M:%SZ'),
            "full_name": f"{client_record.first_name} {client_record.last_name}",
            "patient_email": client_record.email,
            "pb_link": f"https://my.practicebetter.io/#/p/clients/{client_record.id}",
            "admin_link": f"https://admin.zappyhealth.com/customers/{client_record.id}",
        }
        response_code = send_email_to_support(template_id, placeholders)
        if response_code == 202:
            print(f"Duplicate order email is sent: {client_record.email}")
            status = "Sent"
        else:
            print(f"Error in sending duplicate order email for user: {client_record.email}")
            status = "Failed"

        create_email_log(
            client_record.id,
            None,
            status,
            email,
            subject,
            None,
            template_id,
            body="Sent using sendgrid template",
        )
    except Exception as e:
        create_email_log(client_record.id, None, 'Failed', email, None, order.id, template_id)
        print(f"Error sending Duplicate order email for order: {order.id} -> {e}")

def send_order_delievered_email(order, client_record):
    from app.services.sengrid_service import send_email
    try:
        subject = "Hi! Your Zappy Health Order Is Delivered."
        email = "Order Delivered Notification"
        template_id = "d-65bf66413b854bf39f188a2e514470b6"
        # if order.order_created_email_sent:
            # return "Email is already sent!"
        placeholders = {"first_name": client_record.first_name, "order_note_link": f"https://my.practicebetter.io/#/u/notes/{order.order_note_id}/view"}
        response_code = send_email(client_record.email, template_id, placeholders)
        if response_code == 202:
            print(f"Order Delivered email is sent: {client_record.email}")
            status = "Sent"
            # order.order_created_email_sent = True
            # for child_order in order.child_orders:
            #     child_order.order_created_email_sent = True
            # db.session.commit()
        else:
            print(f"Error in sending order creation email to user: {client_record.email}")
            status = "Failed"

        # order_id, client_record_id, template_id, body, name, status, meta_data
        create_email_log(
            client_record.id,
            None,
            status,
            email,
            subject,
            None,
            template_id,
            body="Sent using sendgrid template",
        )
    except Exception as e:
        create_email_log(client_record.id, None, 'Failed', email, None, order.id, template_id)
        print(f"Error sending SMS for order {order.id}: {e}")

def send_order_creation_email(order, client_record):
    from app.services.sengrid_service import send_email
    try:
        subject = "Hi! Your Zappy Health Order Is Confirmed."
        email = "Order Creation Notification"

        if order.plan_duration == 1:
            template_id = "d-807a3abc3009401d83d13d199bd7710b"
        else:
            template_id = "d-de7ac17db0804f7facde569a2cec793f"
        # if order.order_created_email_sent:
            # return "Email is already sent!"

        response_code = send_email(client_record.email, template_id, {"first_name": client_record.first_name})
        if response_code == 202:
            print(f"Order creation email is sent: {client_record.email}")
            status = "Sent"
            order.order_created_email_sent = True
            for child_order in order.child_orders:
                child_order.order_created_email_sent = True
            db.session.commit()
        else:
            print(f"Error in sending order creation email to user: {client_record.email}")
            status = "Failed"

        # order_id, client_record_id, template_id, body, name, status, meta_data
        create_email_log(
            client_record.id,
            None,
            status,
            email,
            subject,
            None,
            template_id,
            body="Sent using sendgrid template",
        )
    except Exception as e:
        create_email_log(client_record.id, None, 'Failed', email, None, order.id, template_id)
        print(f"Error sending SMS for order {order.id}: {e}")

def send_tracking_email(order, client_record):
    from app.services import send_email, create_ghl_contact
    try:
        email = "Order Tracking Notification"
        template_id = "nfWXGvE3rdTemVnNfAew"
        subject = "Your Order is Ready - Here’s Your Tracking Number!"
        contact_id = client_record.go_high_level_id

        if not contact_id:
            contact_id = create_ghl_contact(order)

            if not contact_id:
                return "GHL contact is not found and created."

        status, email_details = send_email(contact_id, template_id, subject, order)
        if status:
            message_id = email_details.get('messageId')
            create_email_log(client_record.id, message_id, 'Sent', email, email_details, order.id, template_id)

            order.order_tracking_email_sent = True
            for child_order in order.child_orders:
                child_order.order_tracking_email_sent = True

            db.session.commit()
        else:
            create_email_log(client_record.id, None, 'Failed', email, email_details, order.id, template_id)
            print(f"SMS sending failed for order {order.id}")
    except Exception as e:
        create_email_log(client_record.id, None, 'Failed', email, None, order.id, template_id)
        print(f"Error sending SMS for order {order.id}: {e}")

def send_verification_sms(client_record, to_number, from_number, stripe_link):
    message = f"Hi {client_record.first_name}, Zappy here! Please verify your identity by clicking this secure link: {stripe_link}. Thank you!"

    try:
        sms_sid = send_sms(to_number, from_number, message)
        if sms_sid:
            create_sms_log(sms_sid, to_number, from_number, message, None, client_record.id, 'Sent')
            return True
        else:
            create_sms_log('', to_number, from_number, message, None, client_record.id, 'Failed')
            print(f"SMS sending failed for client_record verification --> {client_record.email} with link --> {stripe_link}")
            return False
    except Exception as e:
        create_sms_log('', to_number, from_number, message, None, client_record.id, 'Failed')
        print(f"Error sending SMS for client_record verification --> {client_record.email} with link --> {stripe_link} --> {e}")
        return False

def send_first_welcome_message(client_record, to_number, from_number):
    message = f"Welcome aboard {client_record.first_name}! 🎉 We’ll be calling you later today to walk through your service details. Thanks for your patience—we’re excited to help you get started!"

    try:
        sms_sid = send_sms(to_number, from_number, message)
        if sms_sid:
            create_sms_log(sms_sid, to_number, from_number, message, None, client_record.id, 'Sent')
            return True
        else:
            create_sms_log('', to_number, from_number, message, None, client_record.id, 'Failed')
            print(f"SMS sending failed for client_record verification --> {client_record.email} with link --> {stripe_link}")
            return False
    except Exception as e:
        create_sms_log('', to_number, from_number, message, None, client_record.id, 'Failed')
        print(f"Error sending SMS for client_record verification --> {client_record.email} with link --> {stripe_link} --> {e}")
        return False

def follow_up_form_create_sms_helper(client_record, to_number, from_number, form_link):
    message = (
        f"Hi {client_record.first_name},\n\n"
        f"Your monthly health questionnaire has been generated and is now available in Practice Better. "
        f"Please take a few minutes to complete it today. This helps our providers ensure your treatment "
        f"plan and medication refill remain on track without interruption. You may also complete the form "
        f"by clicking this link:\n\n"
        f"{form_link}\n\n"
        f"Feel free to contact our helpdesk here if you need any further assistance: https://zappyhealth.com"
    )
    try:
        sms_sid = send_sms(to_number, from_number, message)
        if sms_sid:
            create_sms_log(
                sms_sid, to_number, from_number, message, None, client_record.id, 'Sent'
            )
            return True
        else:
            create_sms_log(
                '', to_number, from_number, message, None, client_record.id, 'Failed'
            )
            print(
                f"SMS sending failed for follow up form --> {client_record.email} "
                f"with link --> {form_link}"
            )
            return False
    except Exception as e:
        create_sms_log(
            '', to_number, from_number, message, None, client_record.id, 'Failed'
        )
        print(
            f"Error sending SMS for follow up form --> {client_record.email} "
            f"with link --> {form_link} --> {e}"
        )
        return False

def follow_up_form_reminder_sms_helper(client_record, to_number, from_number, form_link):
    message = (
        f"Hi {client_record.first_name},\n\n"
        f"We noticed your monthly health questionnaire is still incomplete. "
        f"Please log in to Practice Better and submit it as soon as possible. "
        f"Completing this form is required to avoid delays with your medication and care plan. "
        f"You may also complete the form by clicking this link:\n\n"
        f"{form_link}\n\n"
        f"Feel free to contact our helpdesk here if you need any further assistance: https://zappyhealth.com"
    )
    try:
        sms_sid = send_sms(to_number, from_number, message)
        if sms_sid:
            create_sms_log(
                sms_sid, to_number, from_number, message, None, client_record.id, 'Sent'
            )
            return True
        else:
            create_sms_log(
                '', to_number, from_number, message, None, client_record.id, 'Failed'
            )
            print(
                f"SMS sending failed for follow up form (4-day reminder) --> {client_record.email} "
                f"with link --> {form_link}"
            )
            return False
    except Exception as e:
        create_sms_log(
            '', to_number, from_number, message, None, client_record.id, 'Failed'
        )
        print(
            f"Error sending SMS for follow up form (4-day reminder) --> {client_record.email} "
            f"with link --> {form_link} --> {e}"
        )
        return False

def send_upcoming_session_sms_helper(client_record, to_number, from_number, form_link):
    message = (
        f"Hi {client_record.first_name},\n\n"
        f"This is a reminder that your monthly health questionnaire is due tomorrow in Practice Better. "
        f"Please take a few minutes to complete it today to ensure your treatment plan and medication refill remain on track without interruption. "
        f"You may also complete the form by clicking this link:\n\n"
        f"{form_link}\n\n"
        "Feel free to contact our helpdesk here if you need any further assistance: https://zappyhealth.com"
    )
    try:
        sms_sid = send_sms(to_number, from_number, message)
        if sms_sid:
            create_sms_log(
                sms_sid, to_number, from_number, message, None, client_record.id, 'Sent'
            )
            return True
        else:
            create_sms_log(
                '', to_number, from_number, message, None, client_record.id, 'Failed'
            )
            print(
                f"SMS sending failed for upcoming session --> {client_record.email} "
                f"with link --> {form_link}"
            )
            return False
    except Exception as e:
        create_sms_log(
            '', to_number, from_number, message, None, client_record.id, 'Failed'
        )
        print(
            f"Error sending SMS for upcoming session --> {client_record.email} "
            f"with link --> {form_link} --> {e}"
        )
        return False

def send_tracking_sms(order, client_record, to_number, from_number, tracking_number):
    # message = (f"Zappy Health update: Hi {client_record.first_name}. "
    #            f"Your {order.medication} order is ready! 📦 Here is your UPS tracking number: "
    #            f"{tracking_number}. Thank you for your trust. "
    #            "Note: This message cannot be replied to at the moment.")
    message = f"Hi {client_record.first_name}, this is Zappy Health! Here is the tracking number for your order: {tracking_number}. Thank you for your trust."

    try:
        sms_sid = send_sms(to_number, from_number, message)
        if sms_sid:
            create_sms_log(sms_sid, to_number, from_number, message, order.id, client_record.id,'Sent')

            order.sms_sent = True
            for child_order in order.child_orders:
                child_order.sms_sent = True

            db.session.commit()
        else:
            create_sms_log('', to_number, from_number, message, order.id, client_record.id, 'Failed')
            print(f"SMS sending failed for order {order.id}")
    except Exception as e:
        create_sms_log('', to_number, from_number, message, order.id, client_record.id, 'Failed')
        print(f"Error sending SMS for order {order.id}: {e}")

def send_order_delievered_sms(order, client_record, to_number, from_number):
    message = f"Hi {client_record.first_name}, Zappy Health here. Your order has been delivered, and you are ready to get started."
    try:
        sms_sid = send_sms(to_number, from_number, message)
        if sms_sid:
            create_sms_log(sms_sid, to_number, from_number, message, order.id, client_record.id,'Sent')
            # order.sms_sent = True
            # for child_order in order.child_orders:
            #     child_order.sms_sent = True

            # db.session.commit()
        else:
            create_sms_log('', to_number, from_number, message, order.id, client_record.id, 'Failed')
            print(f"SMS sending failed for order {order.id}")
    except Exception as e:
        create_sms_log('', to_number, from_number, message, order.id, client_record.id, 'Failed')
        print(f"Error sending SMS for order {order.id}: {e}")

def send_order_creation_sms(order, client_record, to_number, from_number):
    if order.plan_duration == 1:
        message = f"Hi {client_record.first_name}, your order has been placed, and tracking info will be sent soon! You’re all set on the monthly subscription, just complete your monthly appointment form to stay on track."
    else:
        message = f"Hi {client_record.first_name}, this is Zappy Health. Your order has been placed with the pharmacy, and you'll receive a tracking number soon!"
    try:
        sms_sid = send_sms(to_number, from_number, message)
        if sms_sid:
            create_sms_log(sms_sid, to_number, from_number, message, order.id, client_record.id,'Sent')
            # order.sms_sent = True
            # for child_order in order.child_orders:
            #     child_order.sms_sent = True

            # db.session.commit()
        else:
            create_sms_log('', to_number, from_number, message, order.id, client_record.id, 'Failed')
            print(f"SMS sending failed for order {order.id}")
    except Exception as e:
        create_sms_log('', to_number, from_number, message, order.id, client_record.id, 'Failed')
        print(f"Error sending SMS for order {order.id}: {e}")

def send_session_note_sms(client_record, to_number, from_number, link):
    message = f"Hi {client_record.first_name}, Zappy Health here! Your personal plan is ready and waiting for you to review! This is the first step toward reaching your goals. Take a look and let us know what you think: {link}"
    try:
        sms_sid = send_sms(to_number, from_number, message)
        if sms_sid:
            create_sms_log(sms_sid, to_number, from_number, message, None, client_record.id,'Sent')
            db.session.commit()
        else:
            create_sms_log('', to_number, from_number, message, None, client_record.id, 'Failed')
            db.session.commit()
            print(f"SMS sending failed for Client {to_number}")
    except Exception as e:
        create_sms_log('', to_number, from_number, message, client_record.id, client_record.id, 'Failed')
        print(f"Error sending SMS for {to_number}: {e}")

def send_trustpilot_sms(client_record, to_number, from_number, link):
    message = f"Hi {client_record.first_name}, this is Zappy Health! We've just reviewed your file and sent over your comprehensive plan. If you're finding it helpful, we'd love your feedback! Please leave us a 5-star review using this {link}"
    try:
        sms_sid = send_sms(to_number, from_number, message)
        if sms_sid:
            create_sms_log(sms_sid, to_number, from_number, message, None, client_record.id,'Sent')
            db.session.commit()
        else:
            create_sms_log('', to_number, from_number, message, None, client_record.id, 'Failed')
            db.session.commit()
            print(f"SMS sending failed for Client {to_number}")
    except Exception as e:
        create_sms_log('', to_number, from_number, message, client_record.id, client_record.id, 'Failed')
        print(f"Error sending SMS for {to_number}: {e}")

def send_trustpilot_email(client_record):
    from app.services import create_email_invitation
    try:
        response =  create_email_invitation(client_record.first_name, client_record.email)
        if response.get("status") != 'notsent':
            create_email_log(client_record.id, '', 'Sent', "Trustpilot Email Invitation", response, None, '')
            db.session.commit()
        else:
            create_email_log(client_record.id, '', 'Failed', "Trustpilot Email Invitation", response, None, '')
            db.session.commit()
            print(f"Email sending failed for Client {client_record.email}")
    except Exception as e:
        create_email_log(client_record.id, '', 'Failed', "Trustpilot Email Invitation", response, None, '')
        print(f"Error sending SMS for {client_record.email}: {e}")