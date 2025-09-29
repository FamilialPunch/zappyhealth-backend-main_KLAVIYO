from datetime import datetime, timedelta
import json
import http.client
import json
import time

from app.models import *
from app.models import PbInvoice, ClientRecord, Order, get_tags
from app.services import headers_and_connection_for_platform, get_client
from app.services import task_email_trigger_ic, create_session_note, create_invoice

seven_days_ago = datetime.utcnow() - timedelta(days=10)
recent_forms = FormRequest.query.filter(
    FormRequest.status == 'Reviewed',
    FormRequest.completed_at >= seven_days_ago
).all()

count = 0
for form in recent_forms:
    if not form.pb_invoice:
        if form.package:
            print(f"https://admin.zappyhealth.com/initial-consultations/{form.id}")
            names = get_tags(form.client_record.related_tags)
            if "Sts_cancelled" in names:
                tag_name = "Sts_cancelled"
            else:
                tag_name = ""
            print(tag_name)
            print('-'*100)
            # print(form.id, form.client_record_id, form.completed_at)
            # print(form.client_record.profile)
            profile = form.client_record.profile
            region = profile["address"]["region"] if "address" in profile else ""
            pharmacy = get_pharmacy_by_state(form.client_record, medication)
            print(f"Pharmacy --> {pharmacy}")
            print(f"STATE --> {region}")
            print(f"Medication --> {form.medication}")
            print(f"Starter Pack --> {form.starter_pack}")
            print(f"Package --> {form.package.plan}")
            create_invoice(form)
            count += 1
            print('-'*100)

ids = []
for form in recent_forms:
    if (form.client_record.profile) and (not form.client_record.profile.get('address')):
        # get_client(form.client_record_id)
        # ids.append(str(form.id))
        print(f"https://admin.zappyhealth.com/initial-consultations/{form.id}")
        print(form.id, form.client_record_id, form.completed_at)
        print(form.client_record.profile)
        extracted_data = extract_form_data(form.form_request_data)
        if extracted_data:
            payload = create_api_payload(extracted_data)
            update_pb_client(form.client_record_id, payload)
            # time.sleep(10)
        else:
            print("Failed to extract form data.")

def update_pb_client(client_record_id, payload):
    conn, headers = headers_and_connection_for_platform()
    payload = json.dumps(payload)
    conn.request("PUT", f"/api/consultant/records/{client_record_id}", payload, headers)
    res = conn.getresponse()
    if res.code == 200:
        data = res.read()
        print(data.decode("utf-8"))
    else:
        print(f"Might Be some issue with api --> {client_record_id}")

def create_api_payload(extracted_data):
    payload = {
        "isActive": True,
        "profile": {
            "address": {
                "country": extracted_data['address'].get('country', ""),
                "default": True,
                "locality": extracted_data['address'].get('locality', ""),
                "postalCode": extracted_data['address'].get('postalCode', ""),
                "region": extracted_data['address'].get('region', ""),
                "street": extracted_data['address'].get('street', ""),
            },
            "dateOfBirth": format_date(extracted_data.get('date_of_birth')),
            "dayOfBirth": format_day_of_birth(extracted_data.get('date_of_birth')), # Extract day only
            "emailAddress": extracted_data.get('email', ""),
            "firstName": extracted_data.get('first_name', ""),
            # "gender": extracted_data.get('gender', ""),
            # "genderIdentity": extracted_data.get('gender', ""), # Using gender for genderIdentity as well
            "homePhone": extracted_data.get('home_phone', ""),
            "lastName": extracted_data.get('last_name', ""),
            "middleName": extracted_data.get('middle_name', ""),
            "mobilePhone": extracted_data.get('mobile_phone', ""),
        }
    }
    return payload

def format_date(date_str):
    if date_str:
        try:
            dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            return dt.strftime('%Y-%m-%dT%H:%M:%SZ')
        except ValueError:
            print("Error: Invalid date format. Using default 'string'.")
            return ""
    return ""

def format_day_of_birth(date_str):
    if date_str:
        try:
            dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            return str(dt.day)  # Day as a string
        except ValueError:
            print("Error: Invalid date format. Using default 'string'.")
            return ""
    return ""

def extract_form_data(form_data):
    extracted_data = {}
    try:
        answers = form_data.get('completedForm', {}).get('answers', [])
        if len(answers) > 0:  # Check if answers is not empty
            client_info = answers[0]
            extracted_data['first_name'] = client_info.get('firstName')
            extracted_data['last_name'] = client_info.get('lastName')
            extracted_data['middle_name'] = client_info.get('middleName', '')
            extracted_data['date_of_birth'] = client_info.get('dateOfBirth')
            extracted_data['mobile_phone'] = client_info.get('mobilePhone')
            extracted_data['home_phone'] = client_info.get('homePhone', '')
            extracted_data['email'] = client_info.get('emailAddress')
            extracted_data['gender'] = client_info.get('genderIdentity')
            extracted_data['address'] = client_info.get('address', {})
            if len(answers) > 3:
                try:
                    height_ft = int(answers[1].get('answer', 0) or 0)
                    height_in = int(answers[2].get('answer', 0) or 0)
                    weight_lbs = int(answers[3].get('answer', 0) or 0)
                    extracted_data['height_in_total'] = (height_ft * 12) + height_in
                    extracted_data['weight_lbs'] = weight_lbs
                except ValueError:
                    print("Error: Invalid height or weight data. Skipping.")
            extracted_data['medication_allergies'] = answers[4].get('answer') if len(answers) > 4 else None
            extracted_data['health_conditions'] = answers[5].get('answers') if len(answers) > 5 else None
            extracted_data['current_medications'] = answers[6].get('answer') if len(answers) > 6 else None
            extracted_data['labs_in_last_12_months'] = answers[7].get('answers') if len(answers) > 7 else None
            extracted_data['exercise_routine'] = answers[8].get('answer') if len(answers) > 8 else None
            extracted_data['diet_preferences'] = answers[9].get('answer') if len(answers) > 9 else None
            extracted_data['alcohol_consumption'] = answers[10].get('answer') if len(answers) > 10 else None
            extracted_data['caffeine_intake'] = answers[11].get('answer') if len(answers) > 11 else None
            extracted_data['smoking_habits'] = answers[12].get('answer') if len(answers) > 12 else None
            extracted_data['previous_glp1_use'] = answers[13].get('answer') if len(answers) > 13 else None
            extracted_data['medication_preference'] = answers[14].get('answer') if len(answers) > 14 else None
            extracted_data['program_duration'] = answers[15].get('answer') if len(answers) > 15 else None
            extracted_data['how_did_you_hear_about_us'] = answers[16].get('answer') if len(answers) > 16 else None
            extracted_data['promotional_code'] = answers[17].get('answer') if len(answers) > 17 else None
            extracted_data['terms_and_conditions_acknowledged'] = answers[18].get('answer') if len(answers) > 18 else None
        date_completed_str = form_data.get('dateCompleted')
        if date_completed_str:
            try:
                extracted_data['date_completed'] = datetime.fromisoformat(date_completed_str.replace('Z', '+00:00'))
            except ValueError:
                print("Error: Invalid dateCompleted format.")
        date_created_str = form_data.get('dateCreated')
        if date_created_str:
            try:
                extracted_data['date_created'] = datetime.fromisoformat(date_created_str.replace('Z', '+00:00'))
            except ValueError:
                print("Error: Invalid dateCreated format.")
        return extracted_data
    except (KeyError, TypeError) as e:  # Removed IndexError, added TypeError, kept KeyError
        return None