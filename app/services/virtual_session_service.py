import os
import json
import pytz
import gspread
from datetime import timedelta, datetime, timezone
from oauth2client.service_account import ServiceAccountCredentials
from dotenv import load_dotenv
from urllib.parse import quote

from config import settings
from app.models import  ClientRecord, FormRequest
from app.database import db
from app.services.practice_better_service import (
    refresh_practice_better_auth_token,
    headers_and_connection_for_platform,
    get_client_id_as_per_env
)

load_dotenv()
client_id = os.environ['PRACTICE_BETTER_CLIENT_ID']
client_secret = os.environ['PRACTICE_BETTER_CLIENT_SECRET']
PLATFORM_ENDPOINT = os.environ['PLATFORM_ENDPOINT']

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

time_zone_mapping = {
    "Dateline Standard Time": "Etc/GMT+12",
    "UTC-11": "Etc/GMT+11",
    "Aleutian Standard Time": "America/Adak",
    "Hawaiian Standard Time": "Pacific/Honolulu",
    "Marquesas Standard Time": "Pacific/Marquesas",
    "Alaskan Standard Time": "America/Anchorage",
    "UTC-09": "Etc/GMT+9",
    "New Zealand Standard Time": "Pacific/Auckland",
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

def create_session_in_practice_better(client_record_id, session_datetime, time_zone, local_tz, number_of_sessions, package_id, medication, form_request_id=None):
    from app.workers.jobs.google_sheet_job import update_ic_sheet_worker
    from app.helpers.medication_dose_helper import LONGEVITY_MEDICATIONS_WITH_STACKS
    try:
        localized_session_datetime = local_tz.localize(session_datetime)
        session_datetime_utc = localized_session_datetime.astimezone(pytz.utc)
        session_time = session_datetime_utc.time()
        hours = session_time.hour % 12 or 12
        minutes = session_time.minute
        meridiem = "pm" if session_time.hour >= 12 else "am"
        client_record_id = get_client_id_as_per_env(client_record_id)
        nth_weekday, day_of_week, ordinal_suffix = nth_weekday_of_month(session_datetime_utc)

        if medication in LONGEVITY_MEDICATIONS_WITH_STACKS:
            service_id = "682b340a1c711e056d3188c3"
            recurrence_rule = f"DTSTART:{session_datetime_utc.strftime('%Y%m%dT%H%M%SZ')}\nRRULE:FREQ=WEEKLY;INTERVAL=8"
            friendly_desc = f"Once every 8 weeks"
        else:
            service_id = "6675d6e4995de776aa266444"
            recurrence_rule = f"DTSTART:{session_datetime_utc.strftime('%Y%m%dT%H%M%SZ')}\nRRULE:FREQ=MONTHLY;INTERVAL=1;BYDAY={ordinal_suffix}"
            friendly_desc = f"every month on the {nth_weekday} {day_of_week}"

        payload_dict = {
            "object": "clientsession",
            "clientRecordId": client_record_id,
            "serviceId": service_id,
            "sessionDate": session_datetime_utc.strftime('%Y-%m-%dT%H:%M:%SZ'),
            "timeZone": time_zone,
            "recurring": True,
            "duration": 60,
            "packageInstanceId": package_id,
            "recurringAutomation": {
                "recurrenceOptions": {
                    "recurrenceRule": recurrence_rule,
                    "startDate": session_datetime_utc.strftime('%Y-%m-%dT%H:%M:%SZ'),
                    "count": number_of_sessions,
                    "timeZone": time_zone
                },
                "friendlyRecurrenceDescription": friendly_desc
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
            "asConsultantId": "66fee2c22c52762671f49fd0",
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
            if form_request_id:
                form_request = FormRequest.query.get(form_request_id)
                form_request.has_sessions = True
                db.session.commit()
                update_ic_sheet_worker.apply_async(args=[form_request_id, 'Sessions', 'has_sessions'])
            return data
        else:
            print(f"Some error occured while creating session from Practice better side --> {response.code} <--> {response.read()}")
            return False
    except Exception as e:
        print(f"Unexpected error occured:-----{e}")
        return False

def check_session_availability(session_datetime, local_tz):
    try:
        localized_session_datetime = local_tz.localize(session_datetime)
        utc_session_datetime = localized_session_datetime.astimezone(pytz.utc)
        start_datetime_str = utc_session_datetime.isoformat()
        end_datetime_str = (utc_session_datetime + timedelta(days=1)).isoformat()

        payload = json.dumps([
            {
                "name": "schedule",
                "path": f"api/consultant/schedule?start={quote(start_datetime_str)}&end={quote(end_datetime_str)}&as_consultants=66fee2c22c52762671f49fd0&sessions=True&groupslots=True&requests=True&internal=True&external=True&apiversion=3.0",
                "queryParams": {
                "start": start_datetime_str,
                "end": end_datetime_str,
                "as_consultants": [
                    "66fee2c22c52762671f49fd0"
                ],
                "sessions": True,
                "groupslots": True,
                "requests": True,
                "internal": True,
                "external": True,
                "apiversion": "3.0"
                },
                "method": "GET",
            },
            {
                "name": "availability",
                "path": f"api/consultant/availability/occurrences?start={quote(start_datetime_str)}&end={quote(end_datetime_str)}&rangesonly=True&as_consultants=66fee2c22c52762671f49fd0&events=false&apiversion=3.0",
                "queryParams": {
                    "start": start_datetime_str,
                    "end": end_datetime_str,
                    "rangesonly": True,
                    "as_consultants": ["66fee2c22c52762671f49fd0"],
                    "events": False,
                    "apiversion": "3.0"
                },
                "method": "GET"
            }
        ])

        conn, headers = headers_and_connection_for_platform()
        conn.request("POST", "/api/batch?context=schedule_availability", payload, headers)
        res = conn.getresponse()
        response_data = json.loads(res.read())
        schedule_content = response_data[0].get('content', {})
        # availability_content = response_data[1].get('content', {})
        events = schedule_content.get('events', [])
        if events:
            for event in events:
                event_start = datetime.strptime(event['startDate'], '%Y-%m-%dT%H:%M:%SZ')
                event_end = datetime.strptime(event['endDate'], '%Y-%m-%dT%H:%M:%SZ')
                if event_start <= session_datetime <= event_end:
                    print(f"Session conflict detected with event: {event['name']}")
                    return False

        return True
    except Exception as e:
        print(f"Unexpected Error occured :--- {e}")
        return False

def create_virtual_session(session_datetime, client_record, number_of_sessions, package_id, medication, form_request_id=None):
    try:
        time_zone = client_record.time_zone
        client_id = client_record.id
        if time_zone in time_zone_mapping:
            local_tz = pytz.timezone(time_zone_mapping[time_zone])
        else:
            time_zone = "Pacific Standard Time"
            local_tz = pytz.timezone(time_zone_mapping[time_zone])

        if check_session_availability(session_datetime, local_tz):
            data = create_session_in_practice_better(client_id, session_datetime, time_zone, local_tz, number_of_sessions, package_id, medication, form_request_id)
            return data
        else:
            print(f"Time slot unavailable for session on {session_datetime.strftime('%Y-%m-%d %H:%M:%S')}")
            return False

    except Exception as e:
        print(f"Unexpected error occured:-- {e}")
        return False
