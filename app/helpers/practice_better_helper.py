from app.services import (
    get_invoice_status,
    create_client_package,
    create_payment_plan,
    create_virtual_session,
    get_client_invoices,
    get_client_sessions,
    mark_task_complete,
    send_email
)
from app.models import (
    PbInvoice,
    PbTask,
    VirtualFollowUp,
    Order,
    PbSession, 
    FormRequest
)
from app.helpers.logs_helper import create_email_log
from app.helpers.order_helper import generate_orders, prepare_orders_dict
from app.helpers.medication_dose_helper import (
    HALLANDALE_DOSES_DICT,
    NO_PHARMACY,
    BOOTHWYN_DOSES_DICT,
    BOOTHWYN_DOSES_DICT_VF,
    PLAN_MAP,
    ABSOLUTE_RX_DOSES_DICT,
    DESCRIPTIONS_LONGEBITY,
    LONGEVITY_MEDICATIONS_WITH_STACKS,
    longevity_dict
)
from app.database import db

import random
import time
from sqlalchemy import func
from sqlalchemy.orm import joinedload
from collections import defaultdict
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from sqlalchemy.exc import SQLAlchemyError, IntegrityError

PLAN_MAP = {
    "3 month": 3,
    "2 month": 2,
    "6 month": 6,
    "9 month": 9,
    "Month to month": 1,
}
skip_medications = {"wegovy", "ozempic", "mounjaro", "zepbound"}

def add_ic_orders_to_sheet():
    from app.helpers.order_helper import add_order_in_pharmacy_sheet
    from app.models import get_pharmacy_and_dose_dict
    time_threshold = datetime.utcnow() - timedelta(hours=100)
    orders = Order.query.filter(
        Order.order_date >= time_threshold,
        Order.parent_order_id == None,
        Order.order_source == 'System Generated - IC',
        Order.added_to_sheet == False,
        Order.is_deleted == False,
    ).all()
    for index, order in enumerate(orders):
        print("INDEX -->", index)
        client_record = order.client_record
        form_request = order.form_request
        print(client_record.email, form_request)
        if form_request:
            package = form_request.package
            plan_duration = PLAN_MAP[package.plan]
            pharmacy, dose_dict, is_extended = get_pharmacy_and_dose_dict(form_request)
            orders_dict = []
            if form_request.form_id == "6463f6478b54b82d2bff1bae":
                print("Insurance order are already handle for sheet.")
                order.added_to_sheet = True
                db.session.commit()
                continue
            if form_request.form_id != "67d4844488106d5b16fdb991":
                orders_dict = prepare_orders_dict(form_request, plan_duration, pharmacy)
            print(f"Order ID --> {order.id}")
            print(f"FormRequest ID --> {form_request.id}")
            print(f"ClientRecord ID --> {client_record.id}")
            print(f"Plan Duration --> {plan_duration}")
            print(f"Pharmacy --> {pharmacy}")
            print(f"Order Dict --> {orders_dict}")
            print(f"Order Note ID --> {order.order_note_id}")
            add_order_in_pharmacy_sheet(order, orders_dict, 'IcOrder')
        else:
            print(f"NO FORM FOUND FOR CLIENT  --> {client_record.id}")
        print('-' * 100)

def add_orders_to_sheet():
    from app.helpers.order_helper import add_order_in_pharmacy_sheet, add_order_notes_for_vf, get_pharmacy_by_state
    from app.workers import send_other_medication_email
    sessions = (
        PbSession.query
        .join(PbSession.pb_invoice)  # Join PbInvoice
        .join(PbSession.virtual_follow_up)  # Join VirtualFollowUp
        .join(PbSession.client_record)  # Join ClientRecord to access email
        .filter(
            PbSession.other_medication_notification == False,
            PbSession.pb_invoice.has(PbInvoice.status == 'paid'),  # PbInvoice with status 'paid'
            PbSession.virtual_follow_up.has(VirtualFollowUp.status == 'Reviewed'),  # VirtualFollowUp with status 'Reviewed'
            PbSession.virtual_follow_up.has(VirtualFollowUp.order_date != None),  # Ensure order_date is present
            PbSession.virtual_follow_up.has(func.date(VirtualFollowUp.order_date) < func.current_date()),  # Check order_date < current_date
            PbSession.virtual_follow_up.has(VirtualFollowUp.order_placed == False)  # Ensure order_placed is False
        )
        .all()
    )
    for index, session in enumerate(sessions):
        print("INDEX --> ", index)
        follow_up = session.virtual_follow_up
        print("Sessions", session.id)
        client_record = session.client_record
        combo_medication = session.virtual_follow_up.combo_medication
        if combo_medication and combo_medication != "No Preference":
            medication = combo_medication.capitalize()
            if not follow_up.new_dose:
                print(f"Missing new_dose for combo medication {combo_medication}, skipping order for Follow-Up ID: {follow_up.id}")
                continue
            initial_dose = float(follow_up.new_dose)
            print(f"Using Combo Medication: {medication}, New Dose: {initial_dose}")
        else:
            if follow_up.new_medication:
                medication = follow_up.new_medication.capitalize()
                print(f"New Medication: {medication}")
            else:
                medication = follow_up.medication.capitalize()
                print(f"Medication: {medication}")
            initial_dose = float(follow_up.new_dose) if follow_up.new_dose else float(follow_up.dose or 0)
            print(f"Dose: {initial_dose} (New: {follow_up.new_dose}, Original: {follow_up.dose})")
        if medication.lower() in ['semaglutide-glycine', 'semaglutide-nad+', 'tirzepatide-nad+', 'tirzepatide-glycine', 'tirzepatide']:
            print(client_record.first_name, client_record.last_name)
            print(client_record.email)
            print(session.session_date)
            print("Need to fix Followup Form, continuing...")
            print('-' * 100)
            continue
        pharmacy = get_pharmacy_by_state(client_record, medication, 1)
        if pharmacy == 'Hallandale':
            DOSES_DICT = HALLANDALE_DOSES_DICT
        elif pharmacy == "Novocare" or pharmacy == "Lilly Direct" or pharmacy == "Boothwyn":
            DOSES_DICT = BOOTHWYN_DOSES_DICT
        elif pharmacy == "AbsoluteRx":
            DOSES_DICT = ABSOLUTE_RX_DOSES_DICT
        else:
            DOSES_DICT =  NO_PHARMACY
        print(f"Session ID --> {session.id}")
        print(f"Session Date --> {session.session_date}")
        print(f"Client ID --> {follow_up.client_record_id}")
        print(f"Follow-Up ID --> {follow_up.id}")
        print(f"Pharmacy --> {pharmacy}")
        orders = []
        if medication.lower() in skip_medications:
            print(f"Sending email for {medication}")
            if not session.other_medication_notification:
                session.other_medication_notification = True
                db.session.commit()
                print(f"Sending email for {medication} to support...")
                send_other_medication_email.apply_async(args=[session.id, medication, initial_dose])
        orders, orders_type = longevity_dict(medication, client_record, initial_dose)
        if orders:
            main_order = Order(
                client_record_id=client_record.id,
                order_date=follow_up.order_date,
                vial_size=orders[0].get("vial_size", None),
                initial_dose=float(orders[0].get("dose")),
                tracking_number=None,
                status="Pending",
                pharmacy=pharmacy,
                shipping_carrier=None,
                medication=orders[0].get("medication"),
                units=orders[0].get("units"),
                order_source="System Generated - VF",
                quantity=orders[0].get("quantity", None),
                plan_duration=1
            )
            db.session.add(main_order)
            db.session.commit()
            for item in orders[1:]:
                child_order = Order(
                    client_record_id=client_record.id,
                    order_date=follow_up.order_date,
                    vial_size=item.get("vial_size", None),
                    initial_dose=float(item.get("dose")),
                    tracking_number=None,
                    status="Pending",
                    pharmacy=pharmacy,
                    shipping_carrier=None,
                    medication=item.get("medication"),
                    units=item.get("units"),
                    order_source="System Generated - VF",
                    parent_order_id=main_order.id,
                    quantity=item.get("quantity", None),
                    plan_duration=1
                )
                db.session.add(child_order)
                if main_order.reference_order_ids is None:
                    main_order.reference_order_ids = []
                main_order.reference_order_ids.append(child_order.id)
            db.session.commit()
        else:
            orders_type = False
            medication_doses = sorted(
                    ((float(dose), details) for dose, details in DOSES_DICT.get(medication, {}).items())
                )
            filtered_doses = [
                (dose, details) for dose, details in medication_doses if dose >= initial_dose
            ]
            if not filtered_doses:
                filtered_doses = [(min(medication_doses)[0], min(medication_doses)[1])]
            dose, details = filtered_doses[0]
            if dose.is_integer():
                dose = int(dose)
            main_order = make_vf_order(follow_up, details, medication, dose, pharmacy)
            if main_order:
                orders = [{
                    "dose": dose,
                    "units": details.get('units'),
                    "vial_size": details.get('vial_size'),
                    "quantity": details.get('quantity'),
                    "concentration": details.get('concentration')
                }]
        print(main_order.id, orders)
        time.sleep(10)
        add_order_in_pharmacy_sheet(main_order, orders, 'FollowUpOrder')
        if pharmacy:
            status, note_id = add_order_notes_for_vf(main_order, orders, None, orders_type)
            if status:
                main_order.order_note_id = note_id
                follow_up.order_note_id = note_id
        main_order.pb_session_id = session.id
        follow_up.order_placed = True
        session.order_placed = True
        db.session.commit()
        print('-' * 100)

def make_vf_order(follow_up, details, medication, dose, pharmacy):
    try:
        main_order = Order(
            client_record_id=follow_up.client_record_id,
            order_date=follow_up.order_date,
            vial_size=details.get('vial_size', None),
            initial_dose=dose,
            tracking_number=None,
            status="Pending",
            pharmacy=pharmacy,
            shipping_carrier=None,
            medication=medication,
            units=details.get('units'),
            order_source="System Generated - VF",
            quantity=details.get('quantity'),
            plan_duration=1
        )
        db.session.add(main_order)
        db.session.commit()
        return main_order
    except IntegrityError as e:
        db.session.rollback()
        print("Cannot create order --> " + str(e.orig))
        return False
    except Exception as e:
        print(f"Error creating order --> {follow_up.id}")
        return False


def associate_ic_invoice():
    today = datetime.today()
    ten_days_ago = today - timedelta(days=10)
    ten_days_later = today + timedelta(days=10)

    form_requests = FormRequest.query.options(joinedload(FormRequest.pb_invoice)).filter(
        FormRequest.pb_invoice == None,
        FormRequest.status == "Reviewed",
        FormRequest.created_at.between(ten_days_ago, ten_days_later),
    ).all()

    for form in form_requests:
        client_record_id = form.client_record_id
        latest_invoice = PbInvoice.query.filter_by(client_record_id=client_record_id) \
            .filter(PbInvoice.date_created.between(ten_days_ago, ten_days_later)) \
            .order_by(PbInvoice.date_created.desc()) \
            .first()
        if latest_invoice:
                invoice_metadata = latest_invoice.pb_invoice_metadata or {}
                invoice_number = invoice_metadata.get("invoiceNumber", "").lower()
                if (not latest_invoice.pb_session) and (not invoice_number.startswith("dsc-")):
                    print(f"Associating invoice {latest_invoice.id} with form {form.id}")
                    latest_invoice.form_request_id = form.id
                    payment_data = latest_invoice.date_modified
                    ten_days_ago = payment_data - timedelta(days=10)
                    ten_days_later = payment_data + timedelta(days=10)
                    order = Order.query.filter_by(client_record_id=client_record_id).filter(Order.created_at.between(ten_days_ago, ten_days_later)).first()
                    if order:
                        form.has_order = True
                        form.has_order_temp = True
                    try:
                        db.session.commit()
                        print(f"Successfully associated Invoice {latest_invoice.id} with FormRequest {form.id}")
                    except Exception as e:
                        print(f"Error: {e}")
                        db.session.rollback()
        else:
            print(f"No valid invoice found or already associated for FormRequest {form.id}")

def associate_invoice():
    today = datetime.today()
    ten_days_ago = today - timedelta(days=15)
    ten_days_later = today + timedelta(days=15)
    pb_sessions = PbSession.query.filter(PbSession.pb_invoice_id.is_(None)).filter(PbSession.session_date.between(ten_days_ago, ten_days_later)).all()
    for pb_session in pb_sessions:
        client_record = pb_session.client_record
        if not pb_session.pb_invoice:
            latest_invoice = PbInvoice.query.filter_by(client_record_id=client_record.id) \
                .filter(PbInvoice.date_created.between(ten_days_ago, ten_days_later), PbInvoice.system_generated == False) \
                .order_by(PbInvoice.date_created.desc()) \
                .first()
            if latest_invoice:
                invoice_metadata = latest_invoice.pb_invoice_metadata or {}
                invoice_number = invoice_metadata.get("invoiceNumber", "").lower()
                if (not latest_invoice.pb_session) and (not invoice_number.startswith("dsc-")):
                    print(f"Found invoice {latest_invoice}")
                    pb_session.pb_invoice_id = latest_invoice.id
                    try:
                        db.session.commit()
                        print(f"PbInvoice {latest_invoice.id} is associated with PbSession {pb_session.id}")
                    except Exception as e:
                        print(e)
                        db.session.rollback()
        else:
            print(f"Already created invoice found --> {pb_session.pb_invoice.id}")

def generate_email_invoice_summary(form_request, pharmacy):
    if form_request.form_id == "67d4844488106d5b16fdb991":
        return summary_for_stacks(form_request)
    plan_duration = PLAN_MAP[form_request.package.plan]
    orders = prepare_orders_dict(form_request, plan_duration, pharmacy)
    dose_summary = {}
    for order in orders:
        dose = order.get("dose")
        if dose in dose_summary:
            dose_summary[dose]["orders"] += 1
        else:
            dose_summary[dose] = {
                "orders": 1,
                "vial_size": order.get("vial_size"),
                "concentration": order.get("concentration"),
            }
    order_texts = [f"{data['orders']} order(s) of {form_request.medication}  {dose} mg. " for dose, data in dose_summary.items()]
    if len(order_texts) > 1:
        return ", ".join(order_texts[:-1]) + " and " + order_texts[-1]
    else:
        return order_texts[0]

def summary_for_stacks(form_request):
    medication = form_request.package.medication
    return DESCRIPTIONS_LONGEBITY.get(medication, form_request.package.medication)

def generate_invoice_summary(form_request, pharmacy):
    if form_request.form_id == "67d4844488106d5b16fdb991":
        return summary_for_stacks(form_request), "vial"
    dose_groups = defaultdict(list)
    plan_duration = PLAN_MAP[form_request.package.plan]
    orders = prepare_orders_dict(form_request, plan_duration, pharmacy)
    for order in orders:
        dose = order['dose']
        dose_groups[dose].append(order)
        vial_descriptions = []
    for dose, vial_list in dose_groups.items():
        vial_count = len(vial_list)
        units = vial_list[0]['units']
        concentration = vial_list[0]['concentration']
        vial_size = vial_list[0]['vial_size']
        quantity = int(vial_list[0]['quantity'])
        if quantity > 1:
            vial_description = f"{vial_count} order(s) of {form_request.medication} {dose} mg."# Each order includes: {form_request.medication} ({concentration}, {quantity} vials of {vial_size} mL)"
        else:
            vial_description = f"{vial_count} order(s) of {form_request.medication} {dose} mg."#" Each order includes: {form_request.medication} ({concentration}, {vial_size} mL)"
        vial_descriptions.append(vial_description)
    if len(vial_descriptions) > 1:
        return ", ".join(vial_descriptions[:-1]) + " and " + vial_descriptions[-1], "vials"
    return vial_descriptions[0], "vial"

def parse_iso_date(date_string):
    date_string = date_string.rstrip('Z')
    date_part, seconds_part = date_string.split('.')
    if len(seconds_part) == 2:
        seconds_part += '0'
    elif len(seconds_part) < 2:
        seconds_part = seconds_part.ljust(3, '0')
    elif len(seconds_part) > 3:
        seconds_part = seconds_part[:3]
    date_string = f"{date_part}.{seconds_part}"
    return datetime.fromisoformat(date_string)

def get_random_time():
    start_hour = 9
    end_hour = 17
    random_hour = random.randint(start_hour, end_hour - 1)
    random_minute = random.randint(0, 59)
    if random_hour == end_hour - 1:
        random_minute = random.randint(0, 59)
    return random_hour, random_minute

def create_virtual_session_for_tasks(client_record, task_id):
    task = PbTask.query.filter_by(pb_task_id=task_id).first()
    if task.completed:
        return "Task is already marked as completed."

    invoices, has_more = get_client_invoices(client_record.id)
    if not invoices:
        return "No invoices is found for client on PB."

    latest_paid_invoice = get_latest_paid_invoice(invoices)
    if not latest_paid_invoice:
        return "No paid invoice is found for client on PB."

    sessions = get_client_sessions(client_record.id)
    if len(sessions) > 0:
        mark_task_complete(task_id)
        task.completed = True
        db.session.commit()
        return "Found already created sessions on PB for future."

    payment_date_str = latest_paid_invoice.get('paymentHistory', None)[0].get('paymentDate', None)
    payment_date = parse_iso_date(payment_date_str)
    session_date = payment_date + relativedelta(months=1)
    random_hour, random_minute = get_random_time()
    session_date = session_date.replace(hour=random_hour, minute=random_minute)
    create_virtual_session(session_date, client_record, 10)
    mark_task_complete(task_id)
    task.completed = True
    db.session.commit()

    sessions = get_client_sessions(client_record.id)
    if len(sessions) > 1:
        session_date_str = sessions[-1].get('sessionDate')
        session_date = datetime.strptime(session_date_str, '%Y-%m-%dT%H:%M:%SZ')
        formatted_date_time = session_date.strftime('%a, %b %d @ %I:%M %p')
        contact_id = client_record.go_high_level_id
        template_id = "CrDd1w8ZNCINYGSEuSo5"
        subject = "Stay on Track: Your Virtual Follow-Ups Are Scheduled"
        status, response = send_email(contact_id, template_id, subject, None, formatted_date_time)

        if status:
            create_email_log(client_record.id, response.get('messageId', 'N/A'), 'Sent', 'Session Creation Notification on PB', response)
        else:
            create_email_log(client_record.id, 'N/A', 'Failed', 'Session Creation Notification on PB', response)

    return 'Sessions created suscessfully.'

def check_invoice_payment_status(pb_invoice_id):
    pb_invoice = PbInvoice.query.get(pb_invoice_id)
    status, invoice = get_invoice_status(pb_invoice.pb_invoice_id)
    pb_invoice.pb_invoice_metadata = invoice
    pb_invoice.invoice_number = invoice.get('invoiceNumber')
    if status:
        pb_invoice.status = 'paid'
        db.session.commit()
        return 'Invoice is paid.', True
    else:
        db.session.commit()
        return 'Invoice is not paid yet.', False

def create_package_and_payment_plan_test(pb_invoice_id):
    pb_invoice = PbInvoice.query.get(pb_invoice_id)
    form_request = pb_invoice.form_request
    package = form_request.package
    if pb_invoice.ic_status:
        return "Automation is already done."
    if PLAN_MAP[package.plan] == 9:
        print(package.plan)
        return "Will contact and make 6 month package"
    status, invoice = get_invoice_status(pb_invoice.pb_invoice_id)
    if status:
        payment_date = get_invoice_payment_date(invoice)
        print(f"Payment Date --> {payment_date}")
        if datetime(2025,1,1) > payment_date:
            return "Payment Date is done in 2024, Skipping old cases."
        return("Will process invoice and make Package, PP, Sessions and Order")
    else:
        print('Invoice is not paid yet, Will check in the next iteration...')
        return "Invoice is not paid yet"

def create_package_and_payment_plan(pb_invoice_id, api_call=None):
    try:
        pb_invoice = PbInvoice.query.get(pb_invoice_id)
        form_request = pb_invoice.form_request

        if form_request.form_id == "6463f6478b54b82d2bff1bae" and not api_call:
            return False, "Insurance order is not finalised yet"
        # if form_request.form_id == "67d4844488106d5b16fdb991":
        #     return False, "We are working on longevity order flow."

        package = form_request.package
        package_status = package.is_active
        if package_status == False:
            form_request.status = "On Hold"
            pb_invoice.ic_status = True
            form_request.skip_description = "Package is not active."
            db.session.commit()
            return False, "Package is not active."

        client_record = form_request.client_record
        medication = form_request.medication
        if pb_invoice.ic_status:
            return False, "Automation is already done."

        if PLAN_MAP[package.plan] == 3 and medication.lower() == "tirzepatide":
            print(package.plan)
            form_request.status = "On Hold"
            pb_invoice.ic_status = True
            form_request.skip_description = "Medication is Tirzepatide and Plan is 3 month"
            db.session.commit()
            return False, "Mark on hold Tirzepatide 3 month plan"

        status, invoice = get_invoice_status(pb_invoice.pb_invoice_id)
        if status:
            payment_date = get_invoice_payment_date(invoice)
            print(f"Payment Date --> {payment_date}")
            if datetime(2025,1,1) > payment_date:
                return False, "Payment Date is done in 2024, Skipping old cases."

            pb_invoice.status = 'paid'
            pb_invoice.ic_status = True
            pb_package = package.pb_package
            medication = package.medication
            data_pb_package = pb_package.package_meta_data
            package_notes = f"{pb_package.name} {form_request.dose} mg"
            pb_package_name = pb_package.name
            recurring_amount = package.payment_plan_amount
            main_order, orders_dict = generate_orders(form_request, PLAN_MAP[package.plan], datetime.utcnow(), True)
            db.session.commit()
            print('Invoice is paid. Will mark it and create package, payment plan, sessions and order')
            status, client_package = create_client_package(client_record.id, data_pb_package, package_notes, datetime.utcnow(), form_request)
            if package.plan == "Month to month":
                start_amount = package.payment_plan_amount * package.payment_plan_duration
                consultant_id = data_pb_package.get('consultant', '').get('id', None)
                start_date = datetime.utcnow() + relativedelta(months=1)
                create_payment_plan(client_record, client_package.get('id'), pb_package_name, start_date, consultant_id, recurring_amount, start_amount, form_request)

            if PLAN_MAP[package.plan] == 1:
                number_of_sessions = 10
            else:
                number_of_sessions = PLAN_MAP[package.plan] - 1

            if status:
                if medication in LONGEVITY_MEDICATIONS_WITH_STACKS:
                    session_date = datetime.utcnow() + relativedelta(weeks=8)
                else:
                    session_date = datetime.utcnow() + relativedelta(months=1)
                random_hour, random_minute = get_random_time()
                session_date = session_date.replace(hour=random_hour, minute=random_minute)

                create_virtual_session(session_date, form_request.client_record, number_of_sessions, client_package.get('id'), medication, form_request.id)
            return True, "Automation Done successfully"
        else:
            print('Invoice is not paid yet, Will check in the next iteration...')
            return False, "Invoice is not paid yet"
    except IntegrityError as e:
        db.session.rollback()
        message = "Cannot create order --> " + str(e.orig)
        return False, message
    except Exception as e:
        message = f"Error while processing ic invoice --> {e}"
        return False, message

def manage_package_and_payment_plan():
    pb_invoices = PbInvoice.query.all()
    for pb_invoice in pb_invoices:
        create_package_and_payment_plan(pb_invoice.id)

def get_latest_paid_invoice(invoices):
    latest_paid_invoice = None
    latest_payment_date = None
    for invoice in invoices:
        if invoice['paymentStatus'] == 'paid' and invoice['paymentHistory']:
            latest_date_in_invoice = max(
                datetime.fromisoformat(payment['paymentDate'][:10])
                for payment in invoice['paymentHistory']
            )
            if latest_payment_date is None or latest_date_in_invoice > latest_payment_date:
                latest_paid_invoice = invoice
                latest_payment_date = latest_date_in_invoice
    return latest_paid_invoice


def get_invoice_payment_date(invoice):
    try:
        if invoice and 'paymentHistory' in invoice:
            payment_date = invoice.get('paymentHistory', [{}])[0].get('paymentDate')
            if payment_date:
                try:
                    return datetime.strptime(payment_date, "%Y-%m-%dT%H:%M:%S.%fZ")
                except ValueError:
                    try:
                        return datetime.strptime(payment_date, "%Y-%m-%dT%H:%M:%SZ")
                    except ValueError:
                        print(f"Unable to parse payment date: {payment_date}")
                        return None
            else:
                print("Payment date not found.")
                return None
        else:
            print("Invoice or payment history not found.")
            return None
    except Exception as e:
        print(f"Error: {e}")
        return None

def parse_iso_datetime(date_str):
    try:
        return datetime.strptime(date_str, "%Y-%m-%dT%H:%M:%S.%fZ")
    except ValueError:
        return datetime.strptime(date_str, "%Y-%m-%dT%H:%M:%SZ")

def get_paid_invoice_date_amount(invoice):
    try:
        if invoice and 'paymentHistory' in invoice:
            payment_history = invoice.get('paymentHistory', [])
            payment_date_str = payment_history[0].get('paymentDate', '') if payment_history else ''
            amount = invoice.get('amountPaid', {}).get('amount', 0)
            invoice_created_str = invoice.get('dateCreated', '')
            try:
                invoice_created = parse_iso_datetime(invoice_created_str)
                formatted_invoice_created = invoice_created.strftime("%m/%d/%Y")
            except Exception:
                formatted_invoice_created = 'N/A'
            if payment_date_str:
                try:
                    payment_datetime = parse_iso_datetime(payment_date_str)
                    formatted_payment_date = payment_datetime.strftime("%m/%d/%Y")
                    return formatted_payment_date, float(amount) / 100, formatted_invoice_created
                except Exception as e:
                    print(f"Invalid payment date format: {payment_date_str} | Error: {e}")
                    return None, 'N/A', formatted_invoice_created
            else:
                print("Payment date not found.")
                return None, 'N/A', formatted_invoice_created
        else:
            print("Invoice or payment history not found.")
            return None, 'N/A', 'N/A'
    except Exception as e:
        print(f"Error: {e}")
        return None, 'N/A', 'N/A'