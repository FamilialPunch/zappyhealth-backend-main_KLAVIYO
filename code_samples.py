from datetime import datetime
from sqlalchemy import and_
from sqlalchemy import or_, desc
from app.models.form_request import PR_FORMS

def get_tags(tag_ids):
    tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    return [tag.to_dict()["name"] for tag in tags]

start_date = datetime(2025, 9, 1)
end_date = datetime(2025, 9, 4)


form_requests = (
    FormRequest.query.filter(
        or_(
            FormRequest.created_at >= start_date,
            FormRequest.completed_at >= start_date
        ),
        or_(
            FormRequest.created_at < end_date,
            FormRequest.completed_at < end_date
        )
    )
    .order_by(desc(FormRequest.completed_at))
    .all()
)
ic_form_requests = []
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
    data = [{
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
    }]
    ic_form_requests.append(data)

import csv
flat_client_list = [item for sublist in ic_form_requests for item in sublist]

with open("ic_form_requests.csv", mode="w", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=flat_client_list[0].keys())
    writer.writeheader()
    writer.writerows(flat_client_list)

print("CSV exported: cancelled_clients.csv")










from datetime import datetime
from sqlalchemy import and_
from sqlalchemy import desc

def get_tags(tag_ids):
    tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    return [tag.to_dict()["name"] for tag in tags]

def get_latest_parent_order(client_record_id):
    return (
        Order.query.filter(
            Order.client_record_id == client_record_id,
            Order.parent_order_id.is_(None),   # ✅ parent order only
            Order.is_deleted == False          # ✅ not deleted
        )
        .order_by(desc(Order.created_at))      # ✅ latest first
        .first()                               # ✅ get only one
    )

start_date = datetime(datetime.utcnow().year, 8, 1)
end_date = datetime(datetime.utcnow().year, 9, 1)

unpaid_august_invoices = []
invoices = (
    PbInvoice.query.filter(
        PbInvoice.date_created >= start_date,
        PbInvoice.date_created < end_date,
        PbInvoice.status == "unpaid"
    ).order_by(PbInvoice.date_created.desc()).all()
)

for index, invoice in enumerate(invoices):
    print(f"INDEX --> {index}")
    client_record = ClientRecord.query.get(invoice.client_record_id)
    if not client_record:
        continue
    tags = get_tags(client_record.related_tags)
    if "Cancelled_Client" in tags or "Sts_cancelled" in tags:
        continue
    last_order = get_latest_parent_order(client_record.id)
    metadata = invoice.pb_invoice_metadata if invoice.pb_invoice_metadata else {}
    total_amount = metadata.get('total', {}).get('amount', '0') or '0'
    data = [{
                "PB ID": client_record.id,
                "First Name": client_record.first_name,
                "Last Name": client_record.last_name,
                "Email": client_record.email,
                "Created At": invoice.date_created.strftime("%m/%d/%Y"),
                "Amount": int(total_amount)/100 if total_amount else 0,
                "PB Invoice Link": f"https://my.practicebetter.io/#/p/clients/{client_record.id}/billing/{invoice.pb_invoice_id}/view",
                "Last Order": last_order.created_at.strftime("%m/%d/%Y") if last_order else "N/A",
                "Admin Link": f"https://admin.zappyhealth.com/customers/{client_record.id}"
            }]
    unpaid_august_invoices.append(data)

import csv

flat_client_list = [item for sublist in unpaid_august_invoices for item in sublist]

with open("august_unpaid_invoices.csv", mode="w", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=flat_client_list[0].keys())
    writer.writeheader()
    writer.writerows(flat_client_list)

print("CSV exported: cancelled_clients.csv")



from datetime import datetime
from sqlalchemy import desc

clients = ClientRecord.query.all()

def get_tags(tag_ids):
    tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    return [tag.to_dict()['name'] for tag in tags]

def get_latest_parent_order(client_record_id):
    return (
        Order.query.filter(
            Order.client_record_id == client_record_id,
            Order.parent_order_id.is_(None),   # ✅ parent order only
            Order.is_deleted == False          # ✅ not deleted
        )
        .order_by(desc(Order.created_at))      # ✅ latest first
        .first()                               # ✅ get only one
    )

client_list = []
count = 0
for index, client_record in enumerate(clients):
    print(f"INDEX --> {index}")
    names = get_tags(client_record.related_tags)   # ✅ fixed (client → client_record)
    if ("Cancelled_Client" in names) or ("Sts_cancelled" in names):
        print("Found cancelled client")
        sessions = (
            PbSession.query.filter(
                PbSession.client_record_id == client_record.id,   # ✅ fixed
                PbSession.cancelled == False,
                PbSession.upcoming == True,
                PbSession.session_date > datetime.utcnow()
            )
            .order_by(PbSession.session_date.asc())
            .all()
        )
        if sessions:
            print("Found active sessions")
            last_order = get_latest_parent_order(client_record.id)
            count = count + 1
            data = [{
                "PB ID": client_record.id,
                "First Name": client_record.first_name,
                "Last Name": client_record.last_name,
                "Email": client_record.email,
                "Cancelled Tag": "YES",
                "Upcoming Sessions Count": len(sessions),
                "Last Order": last_order.created_at.strftime("%m/%d/%Y") if last_order else "N/A",
                "Admin Link": f"https://admin.zappyhealth.com/customers/{client_record.id}"
            }]
            client_list.append(data)







import re

def format_phone_number(phone_number: str) -> str:
    digits = re.sub(r'\D', '', phone_number)
    if len(digits) == 11 and digits.startswith('1'):
        digits = digits[1:]
    return digits if len(digits) == 10 else None

count = 0
for count, a in enumerate(aa, start=1):
    print(count)
    print(f"a.email -------- {a.email}")
    print(f"mobile number ------------ {a.mobile_phone}")
    if a.mobile_phone:
        new_number = format_phone_number(a.mobile_phone)
        print(f"New phone number --------- {new_number}")
        a.phone_number_kc = new_number
        db.session.commit()
    print("-" * 100)

virtual_follow_ups = VirtualFollowUp.query.filter(VirtualFollowUp.order_placed == True).all()


for aa in virtual_follow_ups:
    print(f"FollowUp ID --> {aa.id}")
    print()
    print(f"Session Note --> {aa.session_note_id}")
    print(f"Has Placed Order -- {aa.order_placed}")
    client = aa.client_record
    print(f"CLIENT ID --> {client.id}")
    print(client.first_name, client.last_name)
    print(client.email)
    if aa.pb_session:
        print(f"Pb Session id --> {aa.pb_session.id}")
    else:
        print("No Session")
    if aa.pb_invoice:
        print(f"Pb Invoice id --> {aa.pb_invoice.id}")
    else:
        print("No Invoice")
    print("-" * 100)


sessions = (
    PbSession.query
    .join(PbSession.pb_invoice)  # Join PbInvoice
    .join(PbSession.virtual_follow_up)  # Join VirtualFollowUp
    .join(PbSession.client_record)  # Join ClientRecord to access email
    .filter(
        PbSession.pb_invoice.has(PbInvoice.status == 'paid'),  # PbInvoice with status 'paid'
        PbSession.virtual_follow_up.has(VirtualFollowUp.status == 'Reviewed'),  # VirtualFollowUp with status 'Reviewed'
        ~PbSession.client_record.has(ClientRecord.email.in_(emails_to_exclude)),  # Exclude specific client emails
        PbSession.virtual_follow_up.has(VirtualFollowUp.order_date != None),  # Ensure order_date is present
        PbSession.virtual_follow_up.has(VirtualFollowUp.order_placed == False)
    )
    .all())


recent_orders = Order.query.filter(
        Order.order_date >= twenty_three_days_ago,
        Order.tracking_number.isnot(None),
        Order.tracking_number != '',
        Order.ups_status != 'Delivered',
        Order.parent_order_id.is_(None)
    ).all()
count = 0
for order in orders:
    count = count + 1
    print(count)
    print(order.tracking_number)
    if not order.tracking_number:
        print(order.client_record.email, order.order_date)
        continue
    data = fetch_tracking_details(order.tracking_number)
    status = data['trackResponse']['shipment'][0]['package'][0]['currentStatus']['description']
    print(status)
    if not order.ups_status == "Delivered":
        order.ups_status = status
        order.status = status
        db.session.commit()



import http.client
import json

from app.models import ClientRecord

client_records = ClientRecord.query.all()
count = 0
for client in client_records[11681:]:
    count = count + 1
    print(count)
    print(count)
    print(f"ClientRecord --> {client.id}")
    packages = client.pb_client_packages
    for package in packages:
        if package:
            name = package.name.lower()
            print(name)
            if ('6 month' in name or '3 month' in name or '9 month' in name or '3-month' in name or '6-month' in name or '9-month' in name):
                delete_client_package(package.pb_client_package_id)

def delete_client_package(package_id):
    try:
        print(f"Package ID --> {package_id}")
        conn, headers = headers_and_connection_for_platform()
        conn.request("GET", f"/api/consultant/packages/instances/{package_id}", None, headers)
        res = conn.getresponse()
        if res.status == 200:
            response_data = json.loads(res.read().decode("utf-8"))
            paymentplan_id = response_data.get("paymentAutomationId")
            if paymentplan_id:
                print(paymentplan_id)
                print(paymentplan_id)
                conn.request("DELETE", f"/api/consultant/automations/{paymentplan_id}", None, headers)
                res = conn.getresponse()
                if res.status == 200:
                    print("Deleted Payment Plan")
                else:
                    print(f"Failed to delete payment plan. Status: {res.status}")
            else:
                print("Payment plan ID not found in the response.")
        else:
            print(f"Failed to fetch package details. Status: {res.status}")
        print("-" * 100)
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        conn.close()


def trim_last_session(current_user_email, session_id):
    try:
        conn, headers = headers_and_connection()
        payload = json.dumps(
            {
                "cancelPendingBookings": False,
                "cancelRecurringAutomations": True,
                "notes": f"cancelled by {current_user_email}",
                "notify": False,
            }
        )

        conn.request(
            "POST",
            f"consultant/sessions/{session_id}/cancel",
            payload,
            headers,
        )

        res = conn.getresponse()
        if res != 200:
            raise Exception(
                f"Error in cancelling client session: {res.code} {res.reason}"
            )
        else:
            print(f"Client session ({session_id}) is cancelled!")

    except Exception as e:
        print(f"Error in cancelling client session {session_id}: {e}")
        return False


def retreive_and_cancel_client_session(current_user_email, client_id, package_name):
    try:
        conn, headers = headers_and_connection()
        conn.request(
            "GET",
            f"/consultant/sessions?records=[{client_id}]",
            "",
            headers,
        )
        res = conn.getresponse()

        if res.code != 200:
            raise Exception(
                f"Error in retreiveng client sessions for client {client_id}: {res.code} {res.reason}"
            )

        data_string = res.read()
        sessions_object = json.loads(data_string.decode("utf-8"))
        sessions = sessions_object["items"]

        if "3 month" in package_name:
            package_duration = 3
        elif "9 month" in package_name:
            package_duration = 9
        else:
            package_duration = 1

        if (package_duration == 3 and sessions_object["count"] == 3) or (
            package_duration == 9 and sessions_object["count"] == 9
        ):
            trim_last_session(
                current_user_email, sessions[0]["id"]
            )  # cancel the last session of the user

    except Exception as e:
        print(f"Error in cancelling client ({client_id}) package: {e}")
        return False



# Session update

consultant_ids = [
    "66fee2c22c52762671f49fd0",
    "66467f1af658331070438569",
    "64496cf85634e620f6865ad4",
]

def get_sessions_for_clients(pb_client_id, consultant_id):
    conn, headers = headers_and_connection_for_platform()
    conn.request(
        "GET",
        f"/api/consultant/automations?as_consultant={consultant_id}&limit=1&links=clientrecord:{pb_client_id}&records={pb_client_id}&sort=date_desc&types=recurringsessionautomation",
        '',
        headers
    )
    res = conn.getresponse()
    data = json.loads(res.read().decode("utf-8"))
    return data.get("items", [])

def update_automation(pb_client_id, consultant_id, count, automation_items):
    recurring_automation_id = automation_items.get("id")
    recurrence_options = automation_items.get("recurrenceOptions", {})
    name = automation_items.get("name")
    if not recurring_automation_id or not recurrence_options:
        return
    payload = {
        "service": {
            "id": "6675d6e4995de776aa266444",
            "consultant": {"id": consultant_id, "object": "consultant"},
            "isShared": True,
            "name": name,
            "serviceTypes": ["virtual"],
            "consultantBookingDefaultServiceType": "virtual",
            "object": "professionalservice",
        },
        "serviceType": "virtual",
        "clientRecordIds": [pb_client_id],
        "duration": 60,
        "markConfirmed": True,
        "recurrenceOptions": {
            "recurrenceRule": recurrence_options.get("recurrenceRule"),
            "startDate": recurrence_options.get("startDate"),
            "excludeDates": [],
            "consultantExcludeDates": {},
            "count": count,
        },
        "id": recurring_automation_id,
        "name": name,
        "object": "recurringsessionautomation",
        "serviceId": "6675d6e4995de776aa266444",
        "hasBuffer": False,
        "notify": False,
    }
    conn, headers = headers_and_connection_for_platform()
    conn.request(
        "PUT",
        f"/api/consultant/automations/{recurring_automation_id}",
        json.dumps(payload),
        headers,
    )
    res = conn.getresponse()
    data = json.loads(res.read().decode("utf-8"))
    return pb_client_id, res.status


client_records = ClientRecord.query.all()
package_type_counts = {
    "3 month": 2,
    "6 month": 5,
    "9 month": 8
}

for client in client_records:
    pb_client_id = client.id

    for package in client.pb_client_packages:
        if not package:
            continue

        package_name = package.name.lower()
        count = package_type_counts.get(package_name, None)

        if count:
            for consultant_id in consultant_ids:
                automation_items = get_sessions_for_clients(pb_client_id, consultant_id)

                if not automation_items:
                    continue

                update_automation(pb_client_id, consultant_id, count, automation_items[0])

import csv
import os
import re
from app.services import *

csv_file_path = os.path.join(os.getcwd(), "31_dec.csv")
excluded_names = [
    'Pre-Follow Up Appointment Questionnaire'
]

consultant_data = {
    "Ashley":"66467f1af658331070438569",
    "Shellane":"674791dc7120aae374abc14e",
    "Kyla":"65d8d21d2c4eb14dba84394c",
    "Madelyn":"664cd6c09767f9cb1e8adcc2",
    "Alysha":"660ad1d9487436bb5f093339",
    "Stephanie":"66295e1ded079f216eb86df6",
}

has_not_forms = []
has_form = []
count = 0
try:
    with open(csv_file_path, mode='r', newline='', encoding='utf-8') as csv_file:
        csv_reader = csv.DictReader(csv_file)
        for row in csv_reader:
            match = re.search(r"/clients/([a-f0-9]+)/", row.get('PB Link'))
            client_record_id = match.group(1)
            if client_record_id:
                count = count + 1
                print(count)
                consultant = row.get('preferred consultant')
                consultant_id = consultant_data.get(consultant)
                activities = fetch_patient_activity(client_record_id)
                if all(activity.get('label') not in excluded_names for activity in activities):
                    print(f"Form not found for --> {client_record_id}")
                    has_not_forms.append({"client_id": client_record_id, "consultant_id": consultant_id})
                else:
                    has_form.append({"client_id": client_record_id, "consultant_id": consultant_id})
                    print(f"Excluded activity found for client_record_id: {client_record_id}")
except FileNotFoundError:
    print(f"CSV file not found at: {csv_file_path}")
except Exception as e:
    print(f"An error occurred: {e}")

aa = PbInvoice.query.filter_by(status='paid').filter(PbInvoice.form_request_id.isnot(None)).all()    
for a in aa:
    form = a.form_request
    print(a.client_record_id)
    print(f"Has Package --> {form.has_package}")
    print(f"Has PP --> {form.has_pp}")
    print(f"Has Order --> {form.has_order}")
    print(f"Has Order Note --> {form.has_order_note}")
    print(50*"-")
    print(50*"-")
    print(50*"-")


import csv
import os
import re
import json
import pytz
import random
from app.services import *
from datetime import datetime, timedelta
from app.models import ClientRecord


csv_file_path = os.path.join(os.getcwd(), "12_dec.csv")
consultant_data = {
    "Ashley":"66467f1af658331070438569",
    "shellane":"674791dc7120aae374abc14e",
    "kyla":"65d8d21d2c4eb14dba84394c",
    "madelyn":"664cd6c09767f9cb1e8adcc2",
    "alysha":"660ad1d9487436bb5f093339",
    "stephanie":"66295e1ded079f216eb86df6",
}

def get_random_time():
    start_hour = 10
    end_hour = 19
    random_hour = random.randint(start_hour, end_hour - 1)
    random_minute = random.randint(0, 59)
    if random_hour == end_hour - 1:
        random_minute = random.randint(0, 59)
    return random_hour, random_minute

def nth_weekday_of_month(date):
    day_of_week = date.strftime('%A')
    day_of_month = date.day
    first_day_of_month = date.replace(day=1)
    nth_weekday = (day_of_month - 1) // 7 + 1
    next_week_same_day = date + timedelta(weeks=1)
    if next_week_same_day.month != date.month:
        ordinal_suffix = f"-1{day_of_week[0:2].upper()}"
    else:
        ordinal_suffix = f"{nth_weekday}{day_of_week[0:2].upper()}"
    return nth_weekday, day_of_week, ordinal_suffix

count = 0
error_ids = []
try:
    with open(csv_file_path, mode='r', newline='', encoding='utf-8') as csv_file:
        csv_reader = csv.DictReader(csv_file)  # Use DictReader to access rows as dictionaries
        for row in csv_reader:
            # print(row)
            match = re.search(r"/clients/([a-f0-9]+)/", row.get('PB Link'))
            client_record_id = match.group(1)
            if client_record_id:
                consultant = row.get('preferred consultant')
                consultant_id = consultant_data.get(consultant)
                count = count + 1
                session_date = datetime.utcnow()
                hours, minutes = get_random_time()
                session_date = session_date.replace(hour=hours, minute=minutes)
                api_status = create_session_in_practice_better(client_record_id, consultant_id, session_date)
                if not api_status:
                    error_ids.append({"client_id": client_record_id, "consultant_id": consultant_id})

except FileNotFoundError:
    print(f"CSV file not found at: {csv_file_path}")
except Exception as e:
    print(f"An error occurred: {e}")


count = 0
new_error_ids = []
for ids in new_new_error_ids:
    client_record_id = ids.get('client_id')
    consultant_id = ids.get('consultant_id')
    sessions = ids.get('sessions')
    session_date = ids.get('session_date')
    hours, minutes = get_random_time()
    session_date = session_date.replace(hour=hours, minute=minutes)
    print(client_record_id, consultant_id, session_date, sessions, session_date)
    api_status = create_session_in_practice_better(client_record_id, consultant_id, session_date, sessions)
    count = count + 1
    print(f"Done for count --> {count}")
    if not api_status:
        new_error_ids.append({"client_id": client_record_id, "consultant_id": consultant_id, "sessions": sessions, 'session_date': session_date})

session_date = datetime.utcnow()
hours, minutes = get_random_time()
session_date = session_date.replace(hour=hours, minute=minutes)
consultant_id = "66fee2c22c52762671f49fd0"
client_record_id = "6662b77639380a84857ab759"
def create_session_in_practice_better(client_record_id, consultant_id, session_date):
    try:
        time_zone_mapping = {
            'India Standard Time': 'Asia/Kolkata',
            'AUS Eastern Standard Time': 'Australia/Sydney',
            'Central Standard Time': 'America/Chicago',
            'GMT Standard Time': 'Europe/London',
            'Central America Standard Time': 'America/Guatemala',
            'SA Pacific Standard Time': 'America/Bogota',
            'US Mountain Standard Time': 'America/Denver',
            'Dateline Standard Time': 'Etc/GMT+12',
            'Mountain Standard Time': 'America/Denver',
            'Turkey Standard Time': 'Europe/Istanbul',
            'Hawaiian Standard Time': 'Pacific/Honolulu',
            'Pacific Standard Time': 'America/Los_Angeles',
            'SA Western Standard Time': 'America/Argentina/Buenos_Aires',
            'Caucasus Standard Time': 'Asia/Tbilisi',
            'Yukon Standard Time': 'America/Whitehorse',
            'Canada Central Standard Time': 'America/Regina',
            'Romance Standard Time': 'Europe/Paris',
            'UTC-11': 'Etc/GMT+11',
            'UTC-02': 'Etc/GMT+2',
            'Alaskan Standard Time': 'America/Anchorage',
            'W. Europe Standard Time': 'Europe/Berlin',
            'Korea Standard Time': 'Asia/Seoul',
            'Eastern Standard Time': 'America/New_York',
            'Eastern Standard Time (Mexico)': 'America/Mexico_City',
            'W. Central Africa Standard Time': 'Africa/Lagos',
            'US Eastern Standard Time': 'America/New_York',
            'SE Asia Standard Time': 'Asia/Bangkok',
            'Atlantic Standard Time': 'America/Puerto_Rico',
            "Haiti Standard Time": "America/Port-au-Prince",
            "Pacific Standard Time (Mexico)": "America/Tijuana"
        }
        client_record = ClientRecord.query.get(client_record_id)
        time_zone = client_record.time_zone
        local_tz = pytz.timezone(time_zone_mapping[time_zone])
        localized_session_datetime = local_tz.localize(session_date)
        session_datetime_utc = localized_session_datetime.astimezone(pytz.utc)
        session_time = session_date.time()
        hours = session_time.hour % 12 or 12
        minutes = session_time.minute
        meridiem = "pm" if session_time.hour >= 12 else "am"
        nth_weekday, day_of_week, ordinal_suffix = nth_weekday_of_month(session_datetime_utc)

        payload_dict = {
            "object": "clientsession",
            "clientRecordId": client_record_id,
            "serviceId": "6675d6e4995de776aa266444",
            "sessionDate": session_datetime_utc.strftime('%Y-%m-%dT%H:%M:%SZ'),
            "timeZone": time_zone,
            "recurring": True,
            "duration": 180,
            "recurringAutomation": {
            "recurrenceOptions": {
                "recurrenceRule": f"DTSTART:{session_datetime_utc.strftime('%Y%m%dT%H%M%SZ')}\nRRULE:FREQ=MONTHLY;INTERVAL=1;BYDAY={ordinal_suffix}",
                "startDate": session_datetime_utc.strftime('%Y-%m-%dT%H:%M:%SZ'),
                "count": 10,
                "timeZone": time_zone
            },
            "friendlyRecurrenceDescription": f"every month on the {nth_weekday} {day_of_week}"
            },
            "serviceType": "virtual",
            "fee": {
                "amount": 0,
                "currency": "usd",
                "object": "money"
            },
            "hasBuffer": False,
            "sessionDay": session_datetime_utc.strftime('%Y-%m-%dT%H:%M:%SZ'),
            "telehealthSettings": {
                "enabled": True,
                "launchApplication": "system"
            },
            "notify": True,
            "sessionTime": {
                "hours": hours,
                "minutes": minutes,
                "meridiem": meridiem
            },
            "markConfirmed": True,
            "asConsultantId": consultant_id,
            "dirty": True
        }
        payload = json.dumps(payload_dict)
        payload = payload.replace("\\n", "\n")
        conn, headers = headers_and_connection_for_platform()
        conn.request("POST", "/api/consultant/sessions", payload, headers)
        response = conn.getresponse()
        if response.code == 200:
            data = json.loads(response.read().decode("utf-8"))
            print(f"Virtual session is created succesfully for id {client_record_id}")
            return True
        else:
            print(response.read().decode("utf-8"))
            print(f"Some error occured while creating session from Practice better side")
            return False
    except Exception as e:
        print(f"Unexpected error occured:-----{e}")
        return False


ids = []
reviewed_requests = FormRequest.query.filter_by(status="Reviewed").all()
excluded_names = [
    'Zappy Prod Portal - Virtual initial consultation',
    'Your Virtual Initial Consultation Recommendations- Please Read !',
    'Your Virtual initial consultation Recommendations- Please Read !'
]

for request in reviewed_requests:
    client_record_id = request.client_record_id  # Extract the client record ID
    activities = fetch_patient_activity(client_record_id)  # Fetch patient activities
    
    # Check if all activity names for the client are outside the excluded list
    if all(activity.get('label') not in excluded_names for activity in activities):
        ids.append(client_record_id)  # Add client_record_id to the list
    else:
        print(f"Excluded activity found for client_record_id: {client_record_id}")


from datetime import datetime, timedelta
seven_days_ago = datetime.now() - timedelta(days=15)
recent_form_requests = FormRequest.query.filter_by(status='Reviewed').filter(FormRequest.created_at >= seven_days_ago).all()
count = 0
for a in recent_form_requests:
    if a.client_record.profile.get('address'):
        pass
    else:
        count = count + 1
        print(f"https://my.practicebetter.io/#/p/clients/{a.client_record_id}/forms/list")


VirtualFollowUp.query.filter_by(form_request_id=id).first()


import csv
from app.services import *

excluded_names = [
    'Recurring Virtual Forms Deadline – No In-Person Attendance. Adjustments will be sent in the app'
]

has_sessions = []
has_not_sessions = []
count = 0
for client_record in has_not_forms:
    client_record_id = client_record.get('client_id')
    consultant_id = client_record.get('consultant_id')
    count = count + 1
    print(count)
    activities = fetch_patient_activity(client_record_id)
    if all(activity.get('label') not in excluded_names for activity in activities):
        has_not_sessions.append({"client_id": client_record_id, "consultant_id": consultant_id})
    else:
        has_sessions.append({"client_id": client_record_id, "consultant_id": consultant_id})
        print(f"Excluded activity found for client_record_id: {client_record_id}")

import time
error_one_one = []
without_error = []
count = 0
for client_record in error_one:
    client_record_id = client_record.get('client_id')
    consultant_id = client_record.get('consultant_id')
    count = count + 1
    print(count, client_record_id, consultant_id)
    status = send_followup_form(client_record_id, consultant_id)
    time.sleep(10)
    if status:
        print(client_record)
        without_error.append({"client_id": client_record_id, "consultant_id": consultant_id})
    else:
        print(client_record)
        error_one_one.append({"client_id": client_record_id, "consultant_id": consultant_id})





followups = VirtualFollowUp.query.filter_by(status="Reviewed").filter(VirtualFollowUp.order_date.isnot(None)).all()
data_array = []
for followup in followups:
    client_record = followup.client_record
    email = client_record.email
    print(email)
    pb_link = f"https://my.practicebetter.io/#/p/clients/{client_record.id}"
    print(pb_link)
    latest_package = PbClientPackage.query.filter(PbClientPackage.client_record_id == client_record.id).order_by(PbClientPackage.date_created.desc()).first()
    if latest_package:
        package_name = latest_package.name
        print(package_name)
    latest_invoice = PbInvoice.query.filter(PbInvoice.client_record_id == client_record.id).order_by(PbInvoice.date_created.desc()).first()
    if latest_invoice:
        paid_date, amount = get_paid_invoice_date_amount(latest_invoice.pb_invoice_metadata)
        print(paid_date, amount)
    session = followup.pb_session
    if session:
        session_date = session.session_date
        print(session_date)
    if followup.pb_invoice:
        invoice_link = f"https://my.practicebetter.io/#/p/clients/{client_record.id}/billing/{followup.pb_invoice.pb_invoice_id}/view"
        print(invoice_link)
    data_array.append({
        "Email": email,
        "Practice Better Link": pb_link,
        "Latest Package Name": package_name,
        "Paid Date": paid_date,
        "Amount": amount,
        "Session Date": session_date.strftime("%m/%d/%Y") if session_date else "N/A",
        "Invoice Link": invoice_link
    })
followups = VirtualFollowUp.query.filter_by(status="Reviewed").filter(VirtualFollowUp.order_date.isnot(None)).all()
data_array = []
for followup in followups:
    client_record = followup.client_record
    invoice_link = f"https://my.practicebetter.io/#/p/clients/{client_record.id}/billing/{followup.pb_invoice.pb_invoice_id}/view"
    print(invoice_link)
 










from sqlalchemy import func
from datetime import datetime, timedelta

# Define the date range
now = datetime.utcnow()
thirty_days_later = now + timedelta(days=30)

# Query for sessions in the next 30 days
result = (
    db.session.query(
        PbSession.user_id,
        PbSession.session_type,
        func.date(PbSession.session_date).label("session_date"),
        func.count(PbSession.id).label("session_count")
    )
    .filter(
        PbSession.upcoming == True,
        PbSession.session_date >= now,
        PbSession.session_date <= thirty_days_later
    )
    .group_by(
        PbSession.user_id,
        PbSession.session_type,
        func.date(PbSession.session_date)
    )
    .order_by(
        PbSession.user_id,
        PbSession.session_type,
        func.date(PbSession.session_date)
    )
    .all()
)

# Print results
for row in result:
    user = User.query.get(row.user_id)
    print(
        f"Consultant Name: {user.first_name} {user.last_name}, "
        f"Session Type: {row.session_type}, "
        f"Session Date: {row.session_date}, "
        f"Session Count: {row.session_count}"
    )





email_list = []  # Initialize an empty list to store emails
with open(filename, mode='r') as file:
    csv_reader = csv.reader(file)
    header = next(csv_reader)  # Skip the header
    for row in csv_reader:
        email = row[1]  # Assuming the email is in the second column (index 1)
        email_list.append(email)  # Add email to the list
        
return email_list


from sqlalchemy import update, delete

# Step 1: Nullify pb_session_id in FormRequest for PbSession rows with user_id == None
db.session.execute(
    update(FormRequest)
    .where(FormRequest.pb_session_id.in_(
        db.session.query(PbSession.id).filter(PbSession.user_id == None)
    ))
    .values(pb_session_id=None)
)

# Step 2: Nullify pb_session_id in VirtualFollowUp for PbSession rows with user_id == None
db.session.execute(
    update(VirtualFollowUp)
    .where(VirtualFollowUp.pb_session_id.in_(
        db.session.query(PbSession.id).filter(PbSession.user_id == None)
    ))
    .values(pb_session_id=None)
)

# Step 3: Delete PbSession rows where user_id == None
db.session.execute(
    delete(PbSession).where(PbSession.user_id == None)
)

# Commit the changes
db.session.commit()







import csv
from sqlalchemy import and_, desc
from datetime import datetime

def parse_flexible_iso8601(date_str):
    if not date_str:
        return None  # Handle None input gracefully
    try:
        # Handle the valid ISO format with or without timezone ('Z')
        if date_str.endswith('Z'):
            date_str = date_str.rstrip('Z')  # Remove 'Z'
        # Handle fractional seconds; pad or truncate to 6 digits
        if '.' in date_str:
            parts = date_str.split('.')
            parts[1] = parts[1].ljust(6, '0')[:6]  # Ensure 6 fractional digits
            date_str = '.'.join(parts)
        return datetime.fromisoformat(date_str)
    except ValueError:
        print(f"Invalid date format: {date_str}")
        return None

def get_tags(tag_ids):
    tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    return [tag.to_dict()['name'] for tag in tags]

client_records = ClientRecord.query.all()
output_csv = "update_data.csv"

with open(output_csv, mode='w', newline='', encoding='utf-8') as file:
    writer = csv.writer(file)
    writer.writerow([
        "Name", "Email", "PB Link", "Tags", "Has Sessions", "Has Packages",
        "Program Name On Invoice", "Order Date", "Invoice Date", "Invoice Paid At", "Has Paid Invoice"
    ])
    count = 0
    for client_record in client_records:
        future_session_for_client = (
            db.session.query(PbSession)
            .filter(
                and_(
                    PbSession.client_record_id == client_record.id,
                    PbSession.session_date > datetime.utcnow()
                )
            )
            .first()
        )
        if future_session_for_client:
            print("Found future sessions")
            continue
        paid_invoice = (
            db.session.query(PbInvoice)
            .filter(PbInvoice.client_record_id == client_record.id, PbInvoice.status == 'paid')
            .order_by(PbInvoice.date_created.desc())
            .first()
        )
        payment_date = None
        if paid_invoice and paid_invoice.pb_invoice_metadata:
            payment_history = paid_invoice.pb_invoice_metadata.get('paymentHistory', [])
            for payment in payment_history:
                payment_date_str = payment.get('paymentDate')
                if payment_date_str:
                    payment_date = parse_flexible_iso8601(payment_date_str)
                    break  # Use the first valid payment date found
        order = Order.query.filter_by(client_record_id=client_record.id).order_by(desc(Order.order_date)).first()
        count += 1
        name = f"{client_record.first_name} {client_record.last_name}"
        email = client_record.email
        pb_link = f"https://my.practicebetter.io/#/p/clients/{client_record.id}/sessions/list"
        tags = ", ".join(get_tags(client_record.related_tags))
        sessions = 'YES' if client_record.pb_sessions else 'NO'
        packages = 'YES' if client_record.pb_client_packages else 'NO'
        item_name = (
            paid_invoice.pb_invoice_metadata.get('lineItems', [{}])[0].get('description', 'N/A')
            if paid_invoice else 'N/A'
        )
        order_date = order.order_date if order else "N/A"
        invoice_created_at = paid_invoice.date_created if paid_invoice else "N/A"
        has_paid_invoice = 'YES' if paid_invoice else "NO"
        print(count)
        writer.writerow([
            name, email, pb_link, tags, sessions, packages,
            item_name, order_date, invoice_created_at, payment_date, has_paid_invoice
        ])

print(f"CSV file '{output_csv}' generated with {count} client records who do not have any future sessions.")



import csv
from sqlalchemy import and_, desc
from datetime import datetime, timedelta

def parse_flexible_iso8601(date_str):
    if not date_str:
        return None
    try:
        if date_str.endswith('Z'):
            date_str = date_str.rstrip('Z')
        if '.' in date_str:
            parts = date_str.split('.')
            parts[1] = parts[1].ljust(6, '0')[:6]
            date_str = '.'.join(parts)
        return datetime.fromisoformat(date_str)
    except ValueError:
        print(f"Invalid date format: {date_str}")
        return None

def get_tags(tag_ids):
    tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    return [tag.to_dict()['name'] for tag in tags]

client_records = ClientRecord.query.all()
output_csv = "users_with_future_sessions.csv"
thirty_days_from_now = datetime.utcnow() + timedelta(days=30)

with open(output_csv, mode='w', newline='', encoding='utf-8') as file:
    writer = csv.writer(file)
    writer.writerow([
        "Name", "Email", "PB Link", "Tags", "Has Sessions", "Has Packages",
        "Program Name On Invoice", "Order Date", "Invoice Date", "Invoice Paid At", "Has Paid Invoice",
        "Session Date", "Session Type", "Consultant"
    ])
    count = 0
    for client_record in client_records:
        future_session_for_client = (
            db.session.query(PbSession)
            .filter(
                and_(
                    PbSession.client_record_id == client_record.id,
                    PbSession.session_date > datetime.utcnow(),
                    PbSession.session_date <= thirty_days_from_now
                )
            )
            .first()
        )
        if not future_session_for_client:
            continue
        paid_invoice = (
            db.session.query(PbInvoice)
            .filter(PbInvoice.client_record_id == client_record.id, PbInvoice.status == 'paid')
            .order_by(PbInvoice.date_created.desc())
            .first()
        )
        payment_date = None
        if paid_invoice and paid_invoice.pb_invoice_metadata:
            payment_history = paid_invoice.pb_invoice_metadata.get('paymentHistory', [])
            for payment in payment_history:
                payment_date_str = payment.get('paymentDate')
                if payment_date_str:
                    payment_date = parse_flexible_iso8601(payment_date_str)
                    break
        order = Order.query.filter_by(client_record_id=client_record.id).order_by(desc(Order.order_date)).first()
        count += 1
        name = f"{client_record.first_name} {client_record.last_name}"
        email = client_record.email
        pb_link = f"https://my.practicebetter.io/#/p/clients/{client_record.id}/sessions/list"
        tags = ", ".join(get_tags(client_record.related_tags))
        sessions = 'YES' if client_record.pb_sessions else 'NO'
        packages = 'YES' if client_record.pb_client_packages else 'NO'
        item_name = (
            paid_invoice.pb_invoice_metadata.get('lineItems', [{}])[0].get('description', 'N/A')
            if paid_invoice else 'N/A'
        )
        order_date = order.order_date if order else "N/A"
        invoice_created_at = paid_invoice.date_created if paid_invoice else "N/A"
        has_paid_invoice = 'YES' if paid_invoice else "NO"
        session_date = future_session_for_client.session_date
        session_type = future_session_for_client.session_type
        consultant = f"{future_session_for_client.user.first_name} {future_session_for_client.user.last_name}"
        print(count)
        writer.writerow([
            name, email, pb_link, tags, sessions, packages,
            item_name, order_date, invoice_created_at, payment_date, has_paid_invoice,
            session_date, session_type, consultant
        ])

print(f"CSV file '{output_csv}' generated with {count} client records who have sessions in the next 30 days.")

import csv
from sqlalchemy import and_
from datetime import datetime, timedelta

def parse_flexible_iso8601(date_str):
    if not date_str:
        return None  # Handle None input gracefully
    try:
        # Handle the valid ISO format with or without timezone ('Z')
        if date_str.endswith('Z'):
            date_str = date_str.rstrip('Z')  # Remove 'Z'
        # Handle fractional seconds; pad or truncate to 6 digits
        if '.' in date_str:
            parts = date_str.split('.')
            parts[1] = parts[1].ljust(6, '0')[:6]  # Ensure 6 fractional digits
            date_str = '.'.join(parts)
        return datetime.fromisoformat(date_str)
    except ValueError:
        print(f"Invalid date format: {date_str}")
        return None

def get_tags(tag_ids):
    tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    return [tag.to_dict()['name'] for tag in tags]

client_records = ClientRecord.query.all()
output_csv = "clients_with_recent_paid_invoices_no_future_sessions.csv"
two_months_ago = (datetime.utcnow() - timedelta(days=60)).replace(tzinfo=None)  # Make offset-naive

with open(output_csv, mode='w', newline='', encoding='utf-8') as file:
    writer = csv.writer(file)
    writer.writerow(["Name", "Email", "PB Link", "Tags", "Has Sessions", "Has Packages", "Has Paid Invoice"])
    count = 0
    for client_record in client_records:
        print(count)
        paid_invoice = (
            db.session.query(PbInvoice)
            .filter(PbInvoice.client_record_id == client_record.id, PbInvoice.status == 'paid')
            .first()
        )
        if not paid_invoice:
            continue
        
        payment_history = paid_invoice.pb_invoice_metadata.get('paymentHistory', [])
        recent_payment = False
        for payment in payment_history:
            payment_date_str = payment.get('paymentDate')  # Correct variable name
            if payment_date_str:
                payment_date = parse_flexible_iso8601(payment_date_str)  # Use payment_date_str
                if payment_date and payment_date >= two_months_ago:
                    recent_payment = True
                    break
        
        if not recent_payment:
            continue
        
        future_session_for_client = (
            db.session.query(PbSession)
            .filter(
                and_(
                    PbSession.client_record_id == client_record.id,
                    PbSession.session_date > datetime.utcnow()
                )
            )
            .first()
        )
        if not future_session_for_client:
            count += 1
            name = f"{client_record.first_name} {client_record.last_name}"
            email = client_record.email
            pb_link = f"https://my.practicebetter.io/#/p/clients/{client_record.id}/sessions/list"
            tags = ", ".join(get_tags(client_record.related_tags))
            sessions = 'YES' if client_record.pb_sessions else 'NO'
            packages = 'YES' if client_record.pb_client_packages else 'NO'
            has_paid_invoice = 'YES'
            writer.writerow([name, email, pb_link, tags, sessions, packages, has_paid_invoice])

print(f"CSV file '{output_csv}' generated with {count} client records who have paid invoices in the last 2 months but no future sessions.")


import csv
from app.workers.jobs.practice_better_job import get_paid_invoice_date_amount
from sqlalchemy.sql import func, cast
from sqlalchemy import DateTime, Integer
from datetime import datetime


december_start = datetime(2024, 10, 1)
december_end = datetime(2024, 12, 30, 23, 59, 59)
paid_invoices = (
    db.session.query(
        PbInvoice.client_record_id,
        func.count(PbInvoice.id).label('invoice_count'),
        func.array_agg(PbInvoice.pb_invoice_id).label('invoice_ids')
    )
    .filter(
        PbInvoice.status == 'paid',
        cast(
            PbInvoice.pb_invoice_metadata['paymentHistory'][0]['paymentDate'].astext, DateTime
        ).between(december_start, december_end),
        cast(PbInvoice.pb_invoice_metadata['total']['amount'].astext, Integer).between(35000, 50000)
    )
    .group_by(PbInvoice.client_record_id)
    .having(func.count(PbInvoice.id) > 0)
    .all()
)

output_csv = "inovices_for_pp_latest_new.csv"

def get_refund_date(payment_history):
    for payment in payment_history:
        if payment.get('refunded') and 'refunds' in payment:
            latest_refund = payment['refunds'][-1]
            refund_date_str = latest_refund.get('dateCreated')
            if refund_date_str:
                print(refund_date_str)
                return refund_date_str
    return None

def get_tags(tag_ids):
    tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    return [tag.to_dict()['name'] for tag in tags]


with open(output_csv, mode='w', newline='', encoding='utf-8') as file:
    writer = csv.writer(file)
    writer.writerow(["Name", "Email", "PB Link", "Package Names", "Latest Paid Inovice Payment Date (350 - 500)", "Latest Paid Invoice Amount", "Last Refund", "Tags"])
    for client_record in paid_invoices:
        client_record_id = client_record[0]
        print(f"ClientRecord --> {client_record_id}")
        client_record = ClientRecord.query.get(client_record_id)
        name = f"{client_record.first_name} {client_record.last_name}"
        email = client_record.email
        pb_link = f"https://my.practicebetter.io/#/p/clients/{client_record.id}"
        packages_name = ', '.join([package.name for package in client_record.pb_client_packages])
        paid_invoice = (
            PbInvoice.query.filter(
                PbInvoice.client_record_id == client_record.id,
                PbInvoice.status == 'paid',
                cast(
                    PbInvoice.pb_invoice_metadata['paymentHistory'][0]['paymentDate'].astext, DateTime
                ).between(december_start, december_end),
                PbInvoice.pb_invoice_metadata['total']['amount'].astext.cast(Integer) > 35000
            )
            .order_by(
                cast(
                    PbInvoice.pb_invoice_metadata['paymentHistory'][0]['paymentDate'].astext, DateTime
                ).asc()
            ).first()
        )
        date, amount = get_paid_invoice_date_amount(paid_invoice.pb_invoice_metadata)
        print('Invoice ID',paid_invoice.id)
        refund = get_refund_date(paid_invoice.pb_invoice_metadata.get('paymentHistory', [])),
        print(paid_invoice.date_created, date, amount)
        names = get_tags(client_record.related_tags)
        if refund[0]:
            print("Refund", refund[0])
            refund = refund[0]
        else:
            refund = ''
        if "Cancelled_Client" in names:
            tag_name = "Cancelled_Client"
        else:
            tag_name = ""
        writer.writerow([name, email, pb_link, packages_name, date, amount, refund, tag_name])
        print('-' * 100)


import csv
import os
import re
from datetime import datetime
from sqlalchemy import func
csv_file_path = os.path.join(os.getcwd(), "tirzepatide_clients.csv")
count = 0
ids = []
try:
    with open(csv_file_path, mode='r', newline='', encoding='utf-8') as csv_file:
        csv_reader = csv.DictReader(csv_file)
        for row in csv_reader:
            status = row.get('Check Status In Db')
            if status:
                email = row.get('EMAIL ADDRESS').strip().lower()
                order_date = datetime.strptime(row.get("Date of order", ""), "%m/%d/%Y")
                client_record = ClientRecord.query.filter_by(email=email).first()
                if client_record:
                    count += 1
                    main_order = Order.query.filter(
                        Order.client_record_id == client_record.id,
                        func.date(Order.order_date) == order_date,
                        Order.parent_order_id.is_(None)
                    ).first()
                    if not main_order:
                    else:
                        if not main_order.tracking_number:
                        if main_order and main_order.ups_status in unique_statuses:
                            print(main_order.ups_status, main_order.order_date, email)
                            ids.append(main_order.id)
                    # print(client_record)
                else:
                    pass
                    # print(email)
except FileNotFoundError:
    print(f"CSV file not found at: {csv_file_path}")
except Exception as e:
    print(f"An error occurred: {e}")

orders = Order.query.filter(Order.id.in_(ids)).all()





aa = PbInvoice.query.filter(PbInvoice.status == "paid", PbInvoice.ic_status==False).filter(PbInvoice.form_request_id.isnot(None)).all()

from app.helpers.practice_better_helper import create_package_and_payment_plan

count = 0
for a in pb_invoices:
    count = count + 1
    print(f"PbInvoice ID --> {a.pb_invoice_id}")
    print(f"ClientRecord ID --> {a.client_record_id}")
    print(count)
    create_package_and_payment_plan(a.id)


from sqlalchemy.orm import joinedload
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

one_hour_ago = datetime.utcnow() - relativedelta(days=4)
count = 0
client_have_orders = []
client_have_not_orders = []
for a in aa:
    latest_order = (
        db.session.query(Order)
        .filter(Order.client_record_id == a.client_record_id)
        .order_by(Order.order_date.desc())
        .first()
    )
    names = get_tags(a.client_record.related_tags)
    if "Cancelled_Client" in names:
        tag_name = "Cancelled_Client"
    else:
        tag_name = ""
    form_request = a.form_request
    package = form_request.package.plan
    if latest_order:
        pass
        # print('Order Found')
        # date, amount = get_paid_invoice_date_amount(a.pb_invoice_metadata)
        # print(f"https://admin.zappyhealth.com/customers/{a.client_record_id}", date.strftime("%m/%d/%Y"), amount, package, tag_name)
        # client_have_orders.append(a.client_record)
    else:
        # print('Order Not Found')
        date, amount = get_paid_invoice_date_amount(a.pb_invoice_metadata)
        print(f"https://admin.zappyhealth.com/customers/{a.client_record_id}", date.strftime("%m/%d/%Y"), amount, package, tag_name)
        client_have_not_orders.append(a.client_record)
        if one_hour_ago < date:
            print("making order")
    # print('-' * 100)

def get_tags(tag_ids):
    tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    return [tag.to_dict()['name'] for tag in tags]

def get_paid_invoice_date_amount(invoice):
    try:
        if invoice and 'paymentHistory' in invoice:
            payment_date = invoice.get('paymentHistory', [{}])[0].get('paymentDate')
            amount = invoice.get('amountPaid', {}).get('amount')
            if payment_date:
                try:
                    payment_datetime = datetime.strptime(payment_date, "%Y-%m-%dT%H:%M:%S.%fZ")
                    formatted_payment_date = payment_datetime.strftime("%m/%d/%Y")
                    return payment_datetime, float(amount)/100
                except ValueError:
                    print(f"Invalid date format: {payment_date}")
                    return 'N/A', 'N/A'
            else:
                print("Payment date not found.")
                return 'N/A', 'N/A'
        else:
            print("Invoice or payment history not found.")
            return 'N/A', 'N/A'
    except Exception as e:
        print(f"Error: {e}")
        return 'N/A', 'N/A'


from app.services import *
from app.workers import *

users = User.query.all()
for user in users:
    if user.pb_consultant_id:
        get_consultant_packages(user.pb_consultant_id)


aa = ClientRecord.query.get('6662b77639380a84857ab759')
db.session.delete(aa)
db.session.commit()
db.session.close()

sync_client_form_requests_job('6662b77639380a84857ab759')

email_logs = EmailLog.query.filter_by(client_record_id="6662b77639380a84857ab759").all()
for email_log in email_logs:
    db.session.delete(email_log)
    db.session.commit()
orders = Order.query.filter_by(client_record_id="6662b77639380a84857ab759").all()
for order in orders:
    db.session.delete(order)
    db.session.commit()
pb_sessions = PbSession.query.filter_by(client_record_id="6662b77639380a84857ab759").all()
for pb_session in pb_sessions:
    db.session.delete(pb_session)
    db.session.commit()
invoices = PbInvoice.query.filter_by(client_record_id="6662b77639380a84857ab759").all()
for invoice in invoices:
    db.session.delete(invoice)
    db.session.commit()
forms = FormRequest.query.filter_by(client_record_id="6662b77639380a84857ab759").all()
for form in forms:
    db.session.delete(form)
    db.session.commit()
followups = VirtualFollowUp.query.filter_by(client_record_id="6662b77639380a84857ab759").all()
for followup in followups:
    db.session.delete(followup)
    db.session.commit()
pb_tasks = PbTask.query.filter_by(client_record_id="6662b77639380a84857ab759").all()
for pb_task in pb_tasks:
    db.session.delete(pb_task)
    db.session.commit()

from app.models.client_record import ClientRecord
from datetime import datetime
import uuid

# Create a client record directly from console
new_client = ClientRecord(
    id=uuid.uuid4().hex[:24],
    first_name="Test",
    last_name="User",
    email="test@example.com",
    mobile_phone="+918816051323",
    phone_number_kc="+918816051323",
    date_created=datetime.utcnow(),
    record_created=datetime.utcnow(),
    record_modified=datetime.utcnow(),
    is_active=True,
    is_child_record=False,
    invitation_sent=False,
    id_uploaded=False,
    stripe_verification=False,
    status="active"
)

db.session.add(new_client)
db.session.commit()

# Print the ID for reference
print(f"Created client with ID: {new_client.id}")





from datetime import datetime, timedelta
from app.services.practice_better_service import get_pb_client_payment_plans

# Current date (March 23, 2025, per your system)
current_date = datetime(2025, 3, 23)

# Calculate the date 2 months ago
two_months_ago = current_date - timedelta(days=60)  # Approximate 2 months as 60 days


def get_tags(tag_ids):
    tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    return [tag.to_dict()['name'] for tag in tags]



# Query to get distinct clients with Tirzepatide orders in the last 2 months
clients = (
    ClientRecord.query
    .join(Order, ClientRecord.id == Order.client_record_id)
    .filter(
        Order.medication == "Tirzepatide",
        Order.order_date >= two_months_ago,
        Order.order_date <= current_date
    )
    .distinct()  # Avoid duplicate clients
    .all()
)

clients_with_orders = (
    db.session.query(ClientRecord, Order.order_date, Order.medication)
    .join(Order, ClientRecord.id == Order.client_record_id)
    .filter(
        Order.medication == "Tirzepatide",
        Order.order_date >= two_months_ago,
        Order.order_date <= current_date
    )
    .distinct(ClientRecord.id)  # Avoid duplicate clients based on ClientRecord.id
    .all()
)

import time
client_list = []
for client, order_date, medication in clients_with_orders:
    names = get_tags(client.related_tags)
    if "Cancelled_Client" in names:
        print(f"Skipping Cancelled_Client account -- {client.first_name}")
        continue
    client_payment_plans, has_more = get_pb_client_payment_plans(client.id)
    if client_payment_plans:
        time.sleep(2)
        plan = client_payment_plans[0] if client_payment_plans else {}
        current_plan_name  = plan.get('name')
        print(current_plan_name)
        result_list = [{
            "client_id": client.id,
            "first_name": client.first_name,
            "last_name": client.last_name,
            "email": client.email,
            "order_date": order_date.isoformat(),
            "medication": medication,
            "plan_name": current_plan_name,
        }]
        client_list.append(result_list)





# Format and print results (example)
client_list = [{
    "id": client.id,
    "first_name": client.first_name,
    "last_name": client.last_name,
    "email": client.email,
    "order_count": len([o for o in client.orders if o.medication == "Tirzepatide" and two_months_ago <= o.order_date <= current_date])
} for client in clients]

print(f"Found {len(client_list)} clients with Tirzepatide orders in the last 2 months:")
for client in client_list:
    print(client)






Dear Support Team,

I hope this message finds you well.

I am currently integrating with the https://api.practicebetter.io/consultant/formrequests API to create a form for a client. When making a POST request to this endpoint, I am receiving a 202 OK response, but the response body is empty. For my workflow, I need to retrieve the created client_form_ID in order to proceed with further integrations on my end.

Could you please ensure that the created client form ID is included in the response body?


For your reference, here is the curl command I am using for the request:

Doc Link --> https://api-docs.practicebetter.io/#/operations/ConsultantFormRequest_SendRequests

curl --request POST \
  --url https://api.practicebetter.io/consultant/formrequests \
  --header 'Authorization: yhF!HyArwlPd5s#Re0yVA4J9BF@ZKXEr' \
  --header 'Content-Type: application/json' \
  --data '{
  "asConsultantId": "string",
  "clientRecordId": "string",
  "clientRecordIds": [
    "string"
  ],
  "formIds": [
    "string"
  ],
  "notes": "string",
  "packageInstanceId": "string",
  "sendNutriQ": true,
  "sendWellnessQuestionnaire": true,
  "sessionId": "string"
}'



