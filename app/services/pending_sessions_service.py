import random
import time
from sqlalchemy import func
from sqlalchemy.orm import joinedload
from collections import defaultdict
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from app.models import *

from app.services import (
    create_virtual_session,
)
from app.helpers.medication_dose_helper import (
    LONGEVITY_MEDICATIONS_WITH_STACKS
)

forms = FormRequest.query.filter(
    FormRequest.has_order == True,
    FormRequest.has_sessions == False,
).all()

PLAN_MAP = {
    "3 month": 3,
    "2 month": 2,
    "6 month": 6,
    "9 month": 6,
    "Month to month": 1,
}

def get_random_time():
    start_hour = 9
    end_hour = 17
    random_hour = random.randint(start_hour, end_hour - 1)
    random_minute = random.randint(0, 59)
    if random_hour == end_hour - 1:
        random_minute = random.randint(0, 59)
    return random_hour, random_minute

def get_tags(tag_ids):
    tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    return [tag.to_dict()['name'] for tag in tags]

current_date = datetime.now() + timedelta(days=1)
count = 0
# forms = []
for form in forms:
    print(form.id)
    count = count + 1
    names = get_tags(form.client_record.related_tags)
    if "Sts_cancelled" in names:
        print("client_record Sts_cancelled")
        print('-'*100)
        continue
    if form.order:
        order_date = form.order.order_date
        print(order_date)
        print(form.client_record_id)
    else:
        order = Order.query.filter(
            Order.client_record_id == form.client_record_id,
            Order.parent_order_id.is_(None),
        ).order_by(Order.created_at.desc()).first()
        order_date = order.order_date
        print(order_date)
        print(form.client_record_id)
    package = form.package
    medication = package.medication
    print(package.plan)
    if PLAN_MAP[package.plan] == 1:
        number_of_sessions = 10
    else:
        number_of_sessions = PLAN_MAP[package.plan] - 1
    print(number_of_sessions)
    if medication in LONGEVITY_MEDICATIONS_WITH_STACKS:
        session_date = order_date + relativedelta(weeks=8)
    else:
        session_date = order_date + relativedelta(months=1)
    random_hour, random_minute = get_random_time()
    session_date = session_date.replace(hour=random_hour, minute=random_minute)
    if session_date < current_date:
        print("Fixed Date")
        print("Fixed Date")
        print("Fixed Date")
        session_date = current_date.replace(hour=random_hour, minute=random_minute)
    print("DATE",session_date)
    print("DATE",session_date)
    print("DATE",session_date)
    print(form.client_record.pb_client_packages)
    print(form.client_record.pb_client_packages)
    print(form.client_record.pb_client_packages)
    packages = form.client_record.pb_client_packages
    create_sessions(form.id)
    print(form.client_record)
    print(f"DONE WITH {count}")
    print('-'*100)

form_id = "a92fe66d-ac2c-4d3d-9823-2eecc8011eea"

def create_sessions(form_id):
    form = FormRequest.query.get(form_id)
    current_date = datetime.now() + timedelta(days=1)
    names = get_tags(form.client_record.related_tags)
    if "Sts_cancelled" in names:
        print("client_record Sts_cancelled")
        print('-'*100)
        return
    if form.order:
        order_date = form.order.order_date
        print(order_date)
        print(form.client_record_id)
    else:
        order = Order.query.filter(
            Order.client_record_id == form.client_record_id,
            Order.parent_order_id.is_(None),
        ).order_by(Order.created_at.desc()).first()
        order_date = order.order_date
        print(order_date)
        print(form.client_record_id)
    package = form.package
    medication = package.medication
    print(package.plan)
    if PLAN_MAP[package.plan] == 1:
        number_of_sessions = 10
    else:
        number_of_sessions = PLAN_MAP[package.plan] - 1
    print(number_of_sessions)
    if medication in LONGEVITY_MEDICATIONS_WITH_STACKS:
        session_date = order_date + relativedelta(weeks=8)
    else:
        session_date = order_date + relativedelta(months=1)
    random_hour, random_minute = get_random_time()
    session_date = session_date.replace(hour=random_hour, minute=random_minute)
    if session_date < current_date:
        print("Fixed Date")
        print("Fixed Date")
        print("Fixed Date")
        session_date = current_date.replace(hour=random_hour, minute=random_minute)
    print("DATE",session_date)
    print("DATE",session_date)
    print("DATE",session_date)
    print(form.client_record.pb_client_packages)
    print(form.client_record.pb_client_packages)
    print(form.client_record.pb_client_packages)
    packages = form.client_record.pb_client_packages
    print(form.client_record)
    if packages:
        package = packages[0]
        create_virtual_session(session_date, form.client_record, number_of_sessions, package.pb_client_package_id, medication, form.id)
        time.sleep(2)
    else:
        create_virtual_session(session_date, form.client_record, number_of_sessions, '', medication, form.id)
        time.sleep(2)
    print('-'*100)