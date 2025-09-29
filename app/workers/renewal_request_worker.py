from celery import shared_task
from config import Config
import random
import time

from app.database import db
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from app.models import (
    PbInvoice,
    RenewalRequest
)
from app.services import *
from app.helpers.manual_order_helper import generate_manual_orders, prepare_manual_orders_dict
from app.helpers.medication_dose_helper import (
    BOOTHWYN_DOSES_DICT_VF,
    LONGEVITY_MEDICATIONS_WITH_STACKS,
    ABSOLUTE_RX_DOSES_DICT,
    longevity_dict
)
from app.helpers.order_helper import (
    add_order_in_pharmacy_sheet,
    get_pharmacy_by_state,
    add_order_notes_for_vf
)

def get_random_time():
    start_hour = 9
    end_hour = 17
    random_hour = random.randint(start_hour, end_hour - 1)
    random_minute = random.randint(0, 59)
    if random_hour == end_hour - 1:
        random_minute = random.randint(0, 59)
    return random_hour, random_minute

@shared_task
def update_renewal_request(pb_invoice_id):
    pb_invoice = PbInvoice.query.get(pb_invoice_id)
    renewal_request = pb_invoice.renewal_request
    if renewal_request and renewal_request.status == "invoiced":
        renewal_request = pb_invoice.renewal_request
        client_record = renewal_request.client_record
        state = client_record.profile.get('address', {}).get('region', None) if client_record.profile else None
        package = renewal_request.package
        pharmacy = get_pharmacy_by_state(client_record, package.medication, 1)
        orders, orders_type = longevity_dict(package.medication, client_record, renewal_request.dose)
        if not orders:
            orders_type = False
            initial_dose = float(renewal_request.dose)
            orders = prepare_manual_orders_dict(package.medication, renewal_request.dose, 1, None, pharmacy)

        main_order = Order(
            client_record_id=client_record.id,
            order_date=datetime.utcnow(),
            vial_size=orders[0].get("vial_size", None),
            initial_dose=float(orders[0].get("dose")),
            tracking_number=None,
            status="Pending",
            pharmacy=pharmacy,
            shipping_carrier=None,
            medication=orders[0].get("medication", package.medication),
            units=orders[0].get("units"),
            order_source="System Generated - Renewal",
            quantity=orders[0].get("quantity", None),
            plan_duration=1
        )
        db.session.add(main_order)
        db.session.commit()
        for item in orders[1:]:
            child_order = Order(
                client_record_id=client_record.id,
                order_date=datetime.utcnow(),
                vial_size=item.get("vial_size", None),
                initial_dose=float(item.get("dose")),
                tracking_number=None,
                status="Pending",
                pharmacy=pharmacy,
                shipping_carrier=None,
                medication=item.get("medication", package.medication),
                units=item.get("units"),
                order_source="System Generated - Renewal",
                parent_order_id=main_order.id,
                quantity=item.get("quantity", None),
                plan_duration=1
            )
            db.session.add(child_order)
            if main_order.reference_order_ids is None:
                main_order.reference_order_ids = []
            main_order.reference_order_ids.append(child_order.id)
        main_order.goals = None
        db.session.commit()

        ## Add order to orders sheet
        add_order_in_pharmacy_sheet(main_order, orders, 'Renewal Order')

        ## Add order notes on pb
        status, note_id = add_order_notes_for_vf(main_order, orders, None, orders_type)
        if status:
            main_order.order_note_id = note_id
        renewal_request.order_id = main_order.id
        pb_package = package.pb_package
        data_pb_package = pb_package.package_meta_data
        package_notes = f"{pb_package.name} {renewal_request.dose} mg"
        pb_package_name = pb_package.name
        recurring_amount = package.payment_plan_amount
        consultant_id = data_pb_package.get('consultant', '').get('id', None)
        start_date = datetime.utcnow() + relativedelta(months=1)

        ## Create MTM package on PB
        status, client_package = create_client_package(client_record.id, data_pb_package, package_notes, datetime.utcnow())
        if status:
            renewal_request.client_package_id = client_package.get('id')

        ## Create MTM payment plan on PB
        data, payload = create_payment_plan(client_record, client_package.get('id'), pb_package_name, start_date, consultant_id, recurring_amount)
        if data:
            renewal_request.payment_plan_id = data.get('id')

        medication = package.medication
        if medication in LONGEVITY_MEDICATIONS_WITH_STACKS:
            session_date = datetime.utcnow() + relativedelta(weeks=8)
        else:
            session_date = datetime.utcnow() + relativedelta(months=1)
        random_hour, random_minute = get_random_time()
        session_date = session_date.replace(hour=random_hour, minute=random_minute)

        ## Create Session Series on PB
        series_data = create_virtual_session(session_date, client_record, 10, client_package.get('id'), medication, None)
        if series_data:
            renewal_request.session_series_id = series_data.get('recurringAutomationId')
        renewal_request.status = 'completed'
        db.session.commit()
    else:
        print("Other PbInvoice")

def create_session_series(renewal_request_id):
    renewal_request = RenewalRequest.query.get(renewal_request_id)

    if not renewal_request or not renewal_request.client_record or not renewal_request.client_package_id or renewal_request.status != "completed":
        return False

    medication = renewal_request.package.medication
    now = datetime.utcnow()

    if medication in LONGEVITY_MEDICATIONS_WITH_STACKS:
        session_date = now + relativedelta(weeks=8)
    else:
        session_date = now + relativedelta(months=1)

    hour, minute = get_random_time()
    session_date = session_date.replace(hour=hour, minute=minute)

    series_data = create_virtual_session(
        session_date,
        renewal_request.client_record,
        10,
        renewal_request.client_package_id,
        medication,
        None
    )
    if series_data:
        renewal_request.session_series_id = series_data.get('recurringAutomationId')
        db.session.commit()
        return True
    return False