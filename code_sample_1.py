from app.helpers.practice_better_helper import create_package_and_payment_plan
import time
aa = PbInvoice.query.filter_by(status='paid').filter(PbInvoice.form_request_id.isnot(None), PbInvoice.ic_status==False).all()

count = 0
for a in aa:
    count = count + 1
    print(f"PbInvoice ID --> {a.id}")
    print(f"PbInvoice ID --> {a.pb_invoice_id}")
    print(f"ClientRecord ID --> {a.client_record_id}")
    print(f"ClientRecord ID --> {a.client_record.email}")
    print(count)
    package = a.form_request.package
    if a.client_record.orders:
        print("Orders Present")
    else:
        print("No orders present")
    print(PLAN_MAP[package.plan])
    print(a.created_at)
    if datetime(2025,1,30) < a.created_at and not a.client_record.orders:
        if PLAN_MAP[package.plan] == 9:
            print("Create orders")
            print("Create orders")
        print('-'*100)
        continue
    print('-'*100)
    # time.sleep(10)

    # create_package_and_payment_plan(a.id)

import csv
import os
import re
import json
import pytz
import random
from app.services import *
from datetime import datetime, timedelta
from app.models import ClientRecord
csv_file_path = os.path.join(os.getcwd(), "31_dec.csv")

consultant_data = {
    "Ashley":"66467f1af658331070438569",
    "Shellane":"674791dc7120aae374abc14e",
    "Kyla":"65d8d21d2c4eb14dba84394c",
    "Madelyn":"664cd6c09767f9cb1e8adcc2",
    "Alysha":"660ad1d9487436bb5f093339",
    "Stephanie":"66295e1ded079f216eb86df6",
}

def get_random_time():
    start_hour = 4
    end_hour = 20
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

def determine_value(input_string):
    if '3' in input_string:
        return 2
    elif '9' in input_string:
        return 8
    else:
        return 10

count = 0
error_ids = []
try:
    with open(csv_file_path, mode='r', newline='', encoding='utf-8') as csv_file:
        csv_reader = csv.DictReader(csv_file)
        for row in csv_reader:
            match = re.search(r"/clients/([a-f0-9]+)/", row.get('PB Link'))
            client_record_id = match.group(1)
            if client_record_id:
                consultant = row.get('preferred consultant').strip()
                print(consultant)
                package_name = row.get('Has Packages').strip()
                number_of_sessions = determine_value(package_name)
                day = row.get('Invoice day').strip()
                consultant_id = consultant_data.get(consultant)
                count = count + 1
                print(f"Done for --> {count}")
                session_date = datetime(2025, 1, int(day))
                hours, minutes = get_random_time()
                print(package_name)
                session_date = session_date.replace(hour=hours, minute=minutes)
                print(consultant_id, client_record_id, number_of_sessions, session_date)
                api_status = create_session_in_practice_better(client_record_id, consultant_id, session_date, number_of_sessions)
                if not api_status:
                    error_ids.append({"client_id": client_record_id, "consultant_id": consultant_id, 'sessions': number_of_sessions, 'session_date': session_date})
                print("-" * 100)
            else:
                print("Not Found")
except FileNotFoundError:
    print(f"CSV file not found at: {csv_file_path}")
except Exception as e:
    print(f"An error occurred: {e}")

def create_session_in_practice_better(client_record_id, consultant_id, session_date, number_of_sessions):
    try:
        time_zone_mapping = {
            "Dateline Standard Time": "Etc/GMT+12",
            "UTC-11": "Etc/GMT+11",
            "Aleutian Standard Time": "America/Adak",
            "Hawaiian Standard Time": "Pacific/Honolulu",
            "Marquesas Standard Time": "Pacific/Marquesas",
            "Alaskan Standard Time": "America/Anchorage",
            "UTC-09": "Etc/GMT+9",
            "Pacific Standard Time (Mexico)": "America/Tijuana",
            "UTC-08": "Etc/GMT+8",
            "Pacific Standard Time": "America/Los_Angeles",
            "US Mountain Standard Time": "America/Phoenix",
            "Mountain Standard Time (Mexico)": "America/Mazatlan",
            "Mountain Standard Time": "America/Denver",
            "Yukon Standard Time": "America/Whitehorse",
            "Central America Standard Time": "America/Guatemala",
            "Central Standard Time": "America/Chicago",
            "Easter Island Standard Time": "Pacific/Easter",
            "Central Standard Time (Mexico)": "America/Mexico_City",
            "Canada Central Standard Time": "America/Regina",
            "SA Pacific Standard Time": "America/Bogota",
            "Eastern Standard Time (Mexico)": "America/Cancun",
            "Eastern Standard Time": "America/New_York",
            "Haiti Standard Time": "America/Port-au-Prince",
            "Cuba Standard Time": "America/Havana",
            "US Eastern Standard Time": "America/Indiana/Indianapolis",
            "Turks And Caicos Standard Time": "America/Grand_Turk",
            "Paraguay Standard Time": "America/Asuncion",
            "Atlantic Standard Time": "America/Halifax",
            "Venezuela Standard Time": "America/Caracas",
            "Central Brazilian Standard Time": "America/Cuiaba",
            "SA Western Standard Time": "America/La_Paz",
            "Pacific SA Standard Time": "America/Santiago",
            "Newfoundland Standard Time": "America/St_Johns",
            "Tocantins Standard Time": "America/Araguaina",
            "E. South America Standard Time": "America/Sao_Paulo",
            "SA Eastern Standard Time": "America/Cayenne",
            "Argentina Standard Time": "America/Argentina/Buenos_Aires",
            "Montevideo Standard Time": "America/Montevideo",
            "Magallanes Standard Time": "America/Punta_Arenas",
            "Saint Pierre Standard Time": "America/Miquelon",
            "Bahia Standard Time": "America/Bahia",
            "UTC-02": "Etc/GMT+2",
            "Greenland Standard Time": "America/Nuuk",
            "Mid-Atlantic Standard Time": "Etc/GMT+2",
            "Azores Standard Time": "Atlantic/Azores",
            "Cape Verde Standard Time": "Atlantic/Cape_Verde",
            "UTC": "Etc/UTC",
            "GMT Standard Time": "Europe/London",
            "Greenwich Standard Time": "Africa/Abidjan",
            "Sao Tome Standard Time": "Africa/Sao_Tome",
            "Morocco Standard Time": "Africa/Casablanca",
            "W. Europe Standard Time": "Europe/Berlin",
            "Central Europe Standard Time": "Europe/Budapest",
            "Romance Standard Time": "Europe/Paris",
            "Central European Standard Time": "Europe/Warsaw",
            "W. Central Africa Standard Time": "Africa/Lagos",
            "GTB Standard Time": "Europe/Bucharest",
            "Middle East Standard Time": "Asia/Beirut",
            "Egypt Standard Time": "Africa/Cairo",
            "E. Europe Standard Time": "Europe/Chisinau",
            "West Bank Standard Time": "Asia/Hebron",
            "South Africa Standard Time": "Africa/Johannesburg",
            "FLE Standard Time": "Europe/Kyiv",
            "Israel Standard Time": "Asia/Jerusalem",
            "South Sudan Standard Time": "Africa/Juba",
            "Kaliningrad Standard Time": "Europe/Kaliningrad",
            "Sudan Standard Time": "Africa/Khartoum",
            "Libya Standard Time": "Africa/Tripoli",
            "Namibia Standard Time": "Africa/Windhoek",
            "Jordan Standard Time": "Asia/Amman",
            "Arabic Standard Time": "Asia/Baghdad",
            "Syria Standard Time": "Asia/Damascus",
            "Turkey Standard Time": "Europe/Istanbul",
            "Arab Standard Time": "Asia/Riyadh",
            "Belarus Standard Time": "Europe/Minsk",
            "Russian Standard Time": "Europe/Moscow",
            "E. Africa Standard Time": "Africa/Nairobi",
            "Volgograd Standard Time": "Europe/Volgograd",
            "Iran Standard Time": "Asia/Tehran",
            "Arabian Standard Time": "Asia/Dubai",
            "Astrakhan Standard Time": "Europe/Astrakhan",
            "Azerbaijan Standard Time": "Asia/Baku"
        }

        client_record = ClientRecord.query.get(client_record_id)
        time_zone = client_record.time_zone

        if time_zone and time_zone in time_zone_mapping:
            local_tz = pytz.timezone(time_zone_mapping[time_zone])
        else:
            local_tz = pytz.utc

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
            "duration": 60,
            "recurringAutomation": {
            "recurrenceOptions": {
                "recurrenceRule": f"DTSTART:{session_datetime_utc.strftime('%Y%m%dT%H%M%SZ')}\nRRULE:FREQ=MONTHLY;INTERVAL=1;BYDAY={ordinal_suffix}",
                "startDate": session_datetime_utc.strftime('%Y-%m-%dT%H:%M:%SZ'),
                "count": number_of_sessions,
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



for id in new_error_ids:
    client_record = ClientRecord.query.get(id.get('client_id'))
    print(client_record.email)
    print(f"https://my.practicebetter.io/#/p/clients/{client_record.id}")
    print(f"Consultant --> {consultant_data.get(id.get('consultant_id'))}")
    print(f"Number of session --> {id.get('sessions')}")
    print("-" * 100)
    print("-" * 100)




try:
    with open(csv_file_path, mode='r', newline='', encoding='utf-8') as csv_file:
        csv_reader = csv.DictReader(csv_file)
        for row in csv_reader:
            print(row)
except FileNotFoundError:
    print(f"CSV file not found at: {csv_file_path}")
except Exception as e:
    print(f"An error occurred: {e}")


result_array = []

for vf in virtual_follow_ups:
    record = {
        "pb_link": f"https://my.practicebetter.io/#/p/clients/{vf.client_record_id}",
        "session_date": vf.pb_session.session_date.strftime("%m/%d/%Y") if vf.pb_session and vf.pb_session.session_date else None,
        "order_place_date": vf.order_date.strftime("%m/%d/%Y") if vf.order_date else None,
        "order_placed": "Yes" if vf.order_placed else "No",
        "invoice_exists": "Yes" if vf.pb_invoice else "No",
        "invoice_link": f"https://my.practicebetter.io/#/p/clients/{vf.client_record_id}/billing/{vf.pb_invoice.pb_invoice_id}/view" if vf.pb_invoice else "N/A",
        "invoice_paid": "Yes" if vf.pb_invoice and vf.pb_invoice.status == "paid" else "No",
    }
    result_array.append(record)



for vf in virtual_follow_ups:
    pb_link = vf.client_record_id
    session_date = vf.pb_session.session_date
    order_place_date = vf.order_date.strftime("%m/%d/%Y")
    if vf.order_placed:
        'Yes'
    else:
        'No'
    if vf.pb_invoice:
        "Yes"
    else:
        "No"
    if vf.pb_invoice and vf.pb_invoice.status == 'paid':
        "Yes"
    else:
        "No"



consultant_data = {
    "66467f1af658331070438569":"Ashley",
    "674791dc7120aae374abc14e": "Shellane",
    "65d8d21d2c4eb14dba84394c": "Kyla",
    "664cd6c09767f9cb1e8adcc2": "Madelyn",
    "660ad1d9487436bb5f093339": "Alysha",
    "66295e1ded079f216eb86df6": "Stephanie",
}




import csv
import os
import re
from app.services import *

csv_file_path = os.path.join(os.getcwd(), "30_dec.csv")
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

has_not_form = []
has_form =[]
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
                print(count)
                consultant = row.get('preferred consultant')
                consultant_id = consultant_data.get(consultant)
                activities = fetch_patient_activity(client_record_id)
                if all(activity.get('label') not in excluded_names for activity in activities):
                    print(f"FORM NOT FOUND --> {client_record_id}")
                    has_not_form.append({"client_id": client_record_id, "consultant_id": consultant_id})
                else:
                    has_form.append({"client_id": client_record_id, "consultant_id": consultant_id})
                    print(f"Excluded activity found for client_record_id: {client_record_id}")
except FileNotFoundError:
    print(f"CSV file not found at: {csv_file_path}")
except Exception as e:
    print(f"An error occurred: {e}")














from datetime import datetime
from uuid import uuid4
from sqlalchemy.orm import Session
from models import db, Pharmacy, DoseFormulation  # Adjust the import according to your project structure
from sqlalchemy.exc import IntegrityError

TIRZEPATIDE_H = { "2.5": { "concentration": "10", "units": "25", "vial_size": "1", "quantity": "1"}, "5": { "concentration": "10", "units": "50", "vial_size": "2", "quantity": "1"}, "7.5": { "concentration": "10", "units": "75", "vial_size": "3", "quantity": "1"}, "10": { "concentration": "10", "units": "100", "vial_size": "4", "quantity": "1"}, "12.5": { "concentration": "10", "units": "125", "vial_size": "5", "quantity": "1"}, "15": { "concentration": "10", "units": "150", "vial_size": "3", "quantity": "2"} }
SEMAGLUTIDE_H = { "0.25": { "concentration": "2.5", "units": "10", "vial_size": "1", "quantity": "1"}, "0.5": { "concentration": "2.5", "units": "20", "vial_size": "1", "quantity": "1"}, "1": { "concentration": "2.5", "units": "40", "vial_size": "2", "quantity": "1"}, "1.7": { "concentration": "2.5", "units": "68", "vial_size": "3", "quantity": "1"}, "2.4": { "concentration": "2.5", "units": "96", "vial_size": "5", "quantity": "1"} }

TIRZEPATIDE_RR = { "2.5": { "concentration": "10", "units": "25", "vial_size": "1", "quantity": "1"}, "5": { "concentration": "10", "units": "50", "vial_size": "2", "quantity": "1"}, "7.5": { "concentration": "10", "units": "75", "vial_size": "3", "quantity": "1"}, "10": { "concentration": "20", "units": "50", "vial_size": "2", "quantity": "1"}, "12.5": { "concentration": "20", "units": "63", "vial_size": "2.5", "quantity": "1"}, "15": { "concentration": "20", "units": "75", "vial_size": "3", "quantity": "1"} }
SEMAGLUTIDE_RR = { "0.25": { "concentration": "2.5", "units": "10", "vial_size": "1", "quantity": "1"}, "0.5": { "concentration": "2.5", "units": "20", "vial_size": "1", "quantity": "1"}, "1": { "concentration": "2.5", "units": "40", "vial_size": "2", "quantity": "1"}, "1.7": { "concentration": "2.5", "units": "68", "vial_size": "4", "quantity": "1"}, "2.4": { "concentration": "2.5", "units": "96", "vial_size": "4", "quantity": "1"} }


HALLANDALE_DOSES_DICT = {
    "Mounjaro": TIRZEPATIDE_H,
    "Zepbound":  TIRZEPATIDE_H,
    "Tirzepatide": TIRZEPATIDE_H,
    "Ozempic": SEMAGLUTIDE_H,
    "Wegovy": SEMAGLUTIDE_H,
    "Semaglutide": SEMAGLUTIDE_H
}
RED_ROCK_DOSES_DICT = {
    "Mounjaro": TIRZEPATIDE_RR,
    "Zepbound":  TIRZEPATIDE_RR,
    "Tirzepatide": TIRZEPATIDE_RR,
    "Ozempic": SEMAGLUTIDE_RR,
    "Wegovy": SEMAGLUTIDE_RR,
    "Semaglutide": SEMAGLUTIDE_RR
}

TIRZEPATIDE_H = { "2.5": { "concentration": "10", "units": "25", "vial_size": "1", "quantity": "1"},
                   "5": { "concentration": "10", "units": "50", "vial_size": "2", "quantity": "1"},
                   "7.5": { "concentration": "10", "units": "75", "vial_size": "3", "quantity": "1"},
                   "10": { "concentration": "10", "units": "100", "vial_size": "4", "quantity": "1"},
                   "12.5": { "concentration": "10", "units": "125", "vial_size": "5", "quantity": "1"},
                   "15": { "concentration": "10", "units": "150", "vial_size": "3", "quantity": "2"} }

SEMAGLUTIDE_H = { "0.25": { "concentration": "2.5", "units": "10", "vial_size": "1", "quantity": "1"},
                   "0.5": { "concentration": "2.5", "units": "20", "vial_size": "1", "quantity": "1"},
                   "1": { "concentration": "2.5", "units": "40", "vial_size": "2", "quantity": "1"},
                   "1.7": { "concentration": "2.5", "units": "68", "vial_size": "3", "quantity": "1"},
                   "2.4": { "concentration": "2.5", "units": "96", "vial_size": "5", "quantity": "1"} }
TIRZEPATIDE_RR = { "2.5": { "concentration": "10", "units": "25", "vial_size": "1", "quantity": "1"}, "5": { "concentration": "10", "units": "50", "vial_size": "2", "quantity": "1"}, "7.5": { "concentration": "10", "units": "75", "vial_size": "3", "quantity": "1"}, "10": { "concentration": "20", "units": "50", "vial_size": "2", "quantity": "1"}, "12.5": { "concentration": "20", "units": "63", "vial_size": "2.5", "quantity": "1"}, "15": { "concentration": "20", "units": "75", "vial_size": "3", "quantity": "1"} }
SEMAGLUTIDE_RR = { "0.25": { "concentration": "2.5", "units": "10", "vial_size": "1", "quantity": "1"}, "0.5": { "concentration": "2.5", "units": "20", "vial_size": "1", "quantity": "1"}, "1": { "concentration": "2.5", "units": "40", "vial_size": "2", "quantity": "1"}, "1.7": { "concentration": "2.5", "units": "68", "vial_size": "4", "quantity": "1"}, "2.4": { "concentration": "2.5", "units": "96", "vial_size": "4", "quantity": "1"} }

HALLANDALE_DOSES_DICT = {
    "Mounjaro": TIRZEPATIDE_H,
    "Zepbound": TIRZEPATIDE_H,
    "Tirzepatide": TIRZEPATIDE_H,
    "Ozempic": SEMAGLUTIDE_H,
    "Wegovy": SEMAGLUTIDE_H,
    "Semaglutide": SEMAGLUTIDE_H
}

RED_ROCK_DOSES_DICT = {
    "Mounjaro": TIRZEPATIDE_RR,
    "Zepbound": TIRZEPATIDE_RR,
    "Tirzepatide": TIRZEPATIDE_RR,
    "Ozempic": SEMAGLUTIDE_RR,
    "Wegovy": SEMAGLUTIDE_RR,
    "Semaglutide": SEMAGLUTIDE_RR
}

pharmacy = Pharmacy(
    name="Hallandale",
    state_codes=["AK", "AZ", "CO", "CT", "DE", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KY", "LA", "ME", "MD", "MA", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY"],
    is_active=True,
    created_at=datetime.utcnow(),  # Set current date/time in UTC
    updated_at=datetime.utcnow()   # Set current date/time in UTC
)
db.session.add(pharmacy)
db.session.commit()
pharmacy = Pharmacy(
    name="RedRock",
    state_codes=["CA", "KS", "MN"],
    is_active=True,
    created_at=datetime.utcnow(),  # Set current date/time in UTC
    updated_at=datetime.utcnow()   # Set current date/time in UTC
)
db.session.add(pharmacy)
db.session.commit()

dose_formulations = []

for pharmacy in Pharmacy.query.all():
    if pharmacy.name == "Hallandale":
        dose_dict = HALLANDALE_DOSES_DICT
    else:
        dose_dict = RED_ROCK_DOSES_DICT
    
    for medication, doses in dose_dict.items():
        for dose, details in doses.items():
            dose_formulations.append({
                "pharmacy_id": pharmacy.id,
                "medication_name": medication,
                "dose": dose,
                "concentration": details["concentration"],
                "units": details["units"],
                "vial_size": details["vial_size"],
                "quantity": details["quantity"]
            })

formulary_entries = []
for medication in dose_formulations:
    formulary_entry = DoseFormulation(
        pharmacy_id=medication['pharmacy_id'],
        medication_name=medication['medication_name'],
        dose=medication['dose'],
        concentration=medication['concentration'],
        units=medication['units'],
        vial_size=medication['vial_size'],
        quantity=medication['quantity'],
        created_at=datetime.utcnow(),  # Set current date/time in UTC
        updated_at=datetime.utcnow()   # Set current date/time in UTC
    )
    formulary_entries.append(formulary_entry)

db.session.bulk_save_objects(formulary_entries)
db.session.commit()


print(f"Total Dose Formulations: {len(dose_formulations)}")
for formulation in dose_formulations:
    print(formulation)



HALLANDALE_DOSES_DICT = {
    "Mounjaro": 6 type of doses,
    "Zepbound":  6 type of doses,
    "Tirzepatide": 6 type of doses,
    "Ozempic": 5 type of doses,
    "Wegovy": 5 type of doses,
    "Semaglutide": 5 type of doses
}

RED_ROCK_DOSES_DICT = {
    "Mounjaro": 6 type of doses,
    "Zepbound":  6 type of doses,
    "Tirzepatide": 6 type of doses,
    "Ozempic": 5 type of doses,
    "Wegovy": 5 type of doses,
    "Semaglutide": 5 type of doses
}

Two pharmacies

Each have 6 diiferect medications, Mounjaro, Zepbound, Tirzepatide have 6 dose types each and Ozempic, Wegovy, Semaglutide have 5 dose types.


so the calculation is -->

2 pharmacy records.
DoseFormulation for each pharmacy is -->

6 medications -->

Three have 6 type of doses each
6*6 = 36

Three have 5 type of doses each
6*5 = 30

Total Dose Formulations = 66







from app.services import *
start_date = datetime(2025, 1, 1)
forms = FormRequest.query.join(
    PbInvoice,  # Join with PbInvoice table
    FormRequest.id == PbInvoice.form_request_id
).filter(
    FormRequest.created_at >= start_date,
    FormRequest.completed == True,
    FormRequest.status == "Reviewed",
    PbInvoice.status == "paid"
).all()

count = 0
double_payment_clients = []
for index, form in enumerate(forms):
    print(index)
    if form.package and form.package.plan == "Month to month":
        print(form.client_record_id)
        plans, status = get_pb_client_payment_plans(form.client_record_id)
        count = count + 1
        if plans:
            installments = plans[0].get("installments")
            has_double_payments, problematic_months = check_if_double_payment_for_single_month(installments)
            if has_double_payments:
                double_payment_clients.append({
                    'client_id': form.client_record_id,
                    'problematic_months': problematic_months
                })
                print(f"WARNING: Client {form.client_record_id} has double payments in months: {list(problematic_months.keys())}")

def check_if_double_payment_for_single_month(installments):
    print(f"Checking installments: {installments}")
    if not installments or not isinstance(installments, list):
        print("No installments or not a list")
        return False, {}
    months_with_installments = {}
    for i, installment in enumerate(installments):
        print(f"Processing installment {i}: {installment}")
        if not isinstance(installment, dict):
            print(f"Installment {i} is not a dictionary, skipping")
            continue
        if 'paymentDate' not in installment:
            print(f"No paymentDate in installment {i}, skipping")
            continue
        try:
            payment_date = installment['paymentDate']
            print(f"Payment date: {payment_date}, type: {type(payment_date)}")
            if isinstance(payment_date, str):
                from datetime import datetime
                if 'Z' in payment_date:
                    payment_date = payment_date.replace('Z', '+00:00')
                try:
                    payment_date = datetime.fromisoformat(payment_date)
                    print(f"Parsed date: {payment_date}")
                except ValueError as e:
                    print(f"ISO format failed: {e}, trying strptime")
                    for fmt in ['%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d']:
                        try:
                            payment_date = datetime.strptime(payment_date, fmt)
                            print(f"Parsed with format {fmt}: {payment_date}")
                            break
                        except ValueError:
                            continue
                    else:
                        print(f"Could not parse date: {payment_date}")
                        continue
            elif not isinstance(payment_date, datetime):
                print(f"Payment date is not a string or datetime: {type(payment_date)}")
                continue
                
        except Exception as e:
            print(f"Error processing payment date: {e}")
            continue
        year_month = f"{payment_date.year}-{payment_date.month:02d}"
        print(f"Year-month: {year_month}")
        if year_month not in months_with_installments:
            months_with_installments[year_month] = []
        months_with_installments[year_month].append({
            'id': installment.get('id', 'unknown'),
            'paymentDate': payment_date,
            'amount': installment.get('charge', {}).get('amount', 0),
            'status': installment.get('installmentStatus', 'unknown')
        })
    print(f"Months with installments: {months_with_installments}")
    multiple_payment_months = {
        month: installments 
        for month, installments in months_with_installments.items() 
        if len(installments) > 1
    }
    print(f"Months with multiple payments: {multiple_payment_months}")
    has_multiple_payments = len(multiple_payment_months) > 0
    return has_multiple_payments, multiple_payment_months



