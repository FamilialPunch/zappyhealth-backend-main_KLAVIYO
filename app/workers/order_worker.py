import os
import io
import csv
from celery import shared_task
from sqlalchemy import exc, or_, desc, asc, func
from app.services import (
    send_sms_and_email_for_order_tracking,
    send_sms_and_email_for_order_creation,
    send_sms_and_email_for_order_delievered,
    # send_email_for_non_availability_of_ids,
    # send_email_for_non_availability_of_ids_48_hours,
    send_verification_pending_alert_to_support_email,
    send_email_to_support_for_blacklisted_patient
)
from app.helpers.email_and_sms_helper import send_order_creation_email
from app.services.sengrid_service import send_order_filtered_csv
from app.models import Order, ClientRecord, User
from config import Config

from ..database import db
from datetime import datetime, timedelta

def get_short_order_note(order):
    from collections import defaultdict
    count_map = defaultdict(int)
    if order.vial_size:
        count_map[order.vial_size] += 1
    try:
        children = list(order.child_orders)
    except:
        children = []
    for child in children:
        if child.vial_size:
            count_map[child.vial_size] += 1
    notes = []
    for vial_size, count in count_map.items():
        label = "vial" if count == 1 else "vials"
        notes.append(f"{count} {label} of {vial_size}ML")
    return ", ".join(notes) if notes else "No order data"

@shared_task
def compose_and_send_order_csv(order_ids, email, user_id, sort_by, sort_order):
    column = getattr(Order, sort_by)
    order_func = desc if sort_order == 'desc' else asc
    orders = Order.query.filter(Order.id.in_(order_ids)).order_by(order_func(column)).all()
    user = User.query.get(user_id)
    placeholders = {
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "request_data_email": email,
        "requested_at": datetime.utcnow().strftime("%m/%d/%Y %H:%M:%S")
    }
    order_lst = []
    for index, order in enumerate(orders):
        print(f"INDEX --> {index}")
        plan_len = len(order.child_orders.all()) + 1
        client_record = order.client_record
        profile = client_record.profile if client_record.profile else {}
        state = profile.get("address", {}).get("region") if "address" in profile else ""
        print(f"STATE CODE --> {state}")
        order_lst.append({
            "Name": f"{client_record.first_name} {client_record.last_name}",
            "Email": client_record.email,
            "State Code": state,
            "Medication": order.medication,
            "Initial Dose": order.initial_dose,
            "Goals": order.goals,
            "Pharmacy": order.pharmacy,
            "Order Date": order.order_date.strftime("%m/%d/%Y %H:%M:%S"),
            "Created At": order.created_at.strftime("%m/%d/%Y %H:%M:%S"),
            "Status": order.ups_status,
            "Order Source": order.order_source,
            "Pharmacy Status": order.pharmacy_order_id if order.parent_order_id else "Not Sent!",
            "Shipping Carrier": order.shipping_carrier,
            "Tracking Number": order.tracking_number,
            "Plan": f"{plan_len} Month",
            "Description": get_short_order_note(order),
            "Created By": f"{getattr(order.created_by_user, 'first_name', '')} {getattr(order.created_by_user, 'last_name', '')}".strip(),
            "Admin Link": f"https://admin.zappyhealth.com/customers/{client_record.id}/billings"
        })
    csv_file = io.StringIO()
    if order_lst:
        writer = csv.DictWriter(csv_file, fieldnames=list(order_lst[0].keys()))
        writer.writeheader()
        writer.writerows(order_lst)
    csv_file.seek(0)
    csv_data = csv_file.getvalue()
    send_order_filtered_csv(csv_data, email, placeholders)

# For now this method is only working for sms
@shared_task
def send_email_sms_for_tracking_number(id):
    order = Order.query.get(id)

    if not Config.is_production():
        return "Only execute in production environment..."

    if order.parent_order_id:
        return "Child order; SMS and email notifications are only sent to parent orders."

    send_sms_and_email_for_order_tracking(order.id)


@shared_task
def send_email_sms_for_order_creation(id):
    order = Order.query.get(id)

    if not Config.is_production():
        return "Only execute in production environment..."

    if order.parent_order_id:
        return "Child order; SMS and email notifications are only sent to parent orders."

    send_sms_and_email_for_order_creation(order.id)

@shared_task
def send_email_to_support_for_blacklisted_patient_worker(id):
    if not Config.is_production():
        return "Only execute in production environment..."

    send_email_to_support_for_blacklisted_patient(id)


# @shared_task
# def send_email_for_non_availability_of_ids_to_support_48_hours(id):
#     if not Config.is_production():
#         return "Only execute in production environment..."

#     client_record = ClientRecord.query.get(id)
#     if not client_record.id_uploaded:
#         send_email_for_non_availability_of_ids_48_hours(client_record.id)
#     else:
#         print("Documents is uploaded into system.")

@shared_task
def send_verification_pending_alert_to_support(id):
    if not Config.is_production():
        return "Only execute in production environment..."

    send_verification_pending_alert_to_support_email(id)


# @shared_task
# def send_email_for_non_availability_of_ids_to_support(id):
#     if not Config.is_production():
#         return "Only execute in production environment..."

#     client_record = ClientRecord.query.get(id)
#     client_record.id_verification_reminder_sent_at = datetime.utcnow()
#     db.session.commit()
#     send_email_for_non_availability_of_ids_to_support_48_hours.apply_async(args=[id], countdown=48*3600)
#     send_email_for_non_availability_of_ids(client_record.id)

@shared_task
def send_email_sms_for_order_delievered(id):
    order = Order.query.get(id)

    if not Config.is_production():
        return "Only execute in production environment..."

    if order.parent_order_id:
        return "Child order; SMS and email notifications are only sent to parent orders."

    send_sms_and_email_for_order_delievered(order.id)