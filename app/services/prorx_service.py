import os
import http.client
import json
from collections import defaultdict
from datetime import datetime
from config import settings, Config

from app.database import db
from app.models import ClientRecord, FormRequest
from app.services.practice_better_service import get_client_id_as_per_env
from app.helpers.order_helper import  prepare_orders_dict

prefect_rx_client_id = os.environ['PERFECT_RX_CLIENT_ID']
prefect_rx_client_secret = os.environ['PERFECT_RX_CLIENT_SECRET']
prefect_rx_client_url = os.environ['PERFECT_RX_URL']

PLAN_MAP = {
    "3 month": 3,
    "2 month": 2,
    "6 month": 6,
    "Month to month": 1,
}

TIRZEPATIDE = { "2.5": { "concentration": "10", "units": "25", "vial_size": "1", }, "5": { "concentration": "10", "units": "50", "vial_size": "2", }, "7.5": { "concentration": "10", "units": "75", "vial_size": "3", }, "10": { "concentration": "20", "units": "50", "vial_size": "2", }, "12.5": { "concentration": "20", "units": "62", "vial_size": "2.5", }, "15": { "concentration": "20", "units": "75", "vial_size": "3", } }
SEMAGLUTIDE = { "0.25": { "concentration": "2.5", "units": "10", "vial_size": "1", }, "0.5": { "concentration": "2.5", "units": "20", "vial_size": "1", }, "1": { "concentration": "2.5", "units": "50", "vial_size": "2", }, "1.7": { "concentration": "2.5", "units": "85", "vial_size": "3", }, "2.4": { "concentration": "2.5", "units": "100", "vial_size": "4", } }
DOSES_DICT = {
    "Mounjaro": TIRZEPATIDE,
    "Zepbound":  TIRZEPATIDE,
    "Tirzepatide": TIRZEPATIDE,
    "Ozempic": SEMAGLUTIDE,
    "Wegovy": SEMAGLUTIDE,
    "Semaglutide": SEMAGLUTIDE
}

def client_pro_rx_id_as_per_env(client_record):
    if Config.is_production():
        return client_record.pro_rx_id
    else:
        return '37984895-31dc-4053-9d69-e15621d2080c'

def refresh_perfect_rx_auth_token():
    try:
        conn = http.client.HTTPSConnection(prefect_rx_client_url)
        payload = json.dumps({
        "credentials": {
            "clientId": prefect_rx_client_id,
            "clientSecret": prefect_rx_client_secret}})
        headers = {
        'Content-Type': 'application/json'
        }
        conn.request("POST", "/v1/oauth2/token", payload, headers)
        res = conn.getresponse()
        response = res.read()
        token = json.loads(response).get("data").get("access_token")
        print("Token refreshed successfully - ProRX")
        return token
    except Exception as e:
        print(f"Error refreshing token: {e}")

def create_patient_on_perfect_rx(client_record, auth_token):
    try:
        client_profile = client_record.profile
        address = client_profile.get('address')
        payload = json.dumps({
            "data": {
                "externalPatientId": client_record.id,
                "firstName": client_record.first_name,
                "lastName": client_record.last_name,
                "dob":  datetime.fromisoformat(client_profile.get('dateOfBirth').replace('Z', '+00:00')).date().strftime('%Y-%m-%d'),
                "gender": client_profile.get('genderIdentity')[0].lower(),
                "contact": {
                    "name": f"{client_record.first_name} {client_record.last_name}",
                    "phoneNumber": client_record.mobile_phone,
                    "emailAddress": client_record.email,
                    "address": {
                        "addressLine1": address.get('street'),
                        "addressLine2": address.get('locality'),
                        "addressCity": address.get('country'),
                        "addressState": address.get('region'),
                        "addressZip": address.get('postalCode')
                    }
                }
            }
        })
        headers = {
            'Accept': 'application/json',
            'Authorization': f'Bearer {auth_token}',
            'Content-Type': 'application/json'
        }
        conn = http.client.HTTPSConnection(prefect_rx_client_url)
        conn.request("POST", "/v1/patients/create", payload, headers)
        res = conn.getresponse()
        data = res.read()
        patientId = json.loads(data).get('data').get('patientId')
        print("Response from API:", data.decode("utf-8"))
        return patientId
    except Exception as e:
        print(f"Error occurred while creating the patient id:-----> {client_record.id}")
        print(f" {e}")

def prepare_orders_dict_new(main_order, plan_duration):
    orders = []
    try:
        goals = classify_order(main_order)
        medication = main_order.medication.capitalize()
        initial_dose = float(main_order.initial_dose)
        medication_doses = sorted(
            ((float(dose), details) for dose, details in DOSES_DICT.get(medication, {}).items())
        )
        if not medication_doses:
            print(f"Error: No doses found for medication {medication} in order ID {main_order.id}")
            return []
        filtered_doses = [
            (dose, details) for dose, details in medication_doses if dose >= initial_dose
        ]
        if not filtered_doses:
            print(f"Error: No valid doses available for order ID {main_order.id} (Medication: {medication}, Initial Dose: {initial_dose})")
            return []
        if goals == "Escalation":
            for i in range(plan_duration):
                dose, details = filtered_doses[i] if i < len(filtered_doses) else filtered_doses[-1]
                if dose.is_integer():
                    dose = int(dose)
                orders.append({
                    "dose": dose,
                    "units": details['units'],
                    "vial_size": details['vial_size'],
                    "concentration": details['concentration']
                })
        elif goals == "Maintenance":
            dose, details = filtered_doses[0]
            if dose.is_integer():
                dose = int(dose)
            orders = [{
                "dose": dose,
                "units": details['units'],
                "vial_size": details['vial_size'],
                "concentration": details['concentration']
            }] * plan_duration
        else:
            dose, details = filtered_doses[0]
            if dose.is_integer():
                dose = int(dose)
            orders = [{
                "dose": dose,
                "units": details['units'],
                "vial_size": details['vial_size'],
                "concentration": details['concentration']
            }]
        return orders

    except Exception as e:
        print(f"An error occurred while processing order ID {main_order.id}: {e}")
        return []


def classify_order(order):
    if not order.child_orders.count():
        return "Simple"
    main_dose = order.initial_dose
    child_doses = [child.initial_dose for child in order.child_orders]
    if all(child_dose == main_dose for child_dose in child_doses):
        return "Maintenance"
    elif any(child_dose > main_dose for child_dose in child_doses):
        return "Escalation"
    else:
        return "Simple"

def placed_client_order_one_time(main_order):
    try:
        # auth_token = refresh_perfect_rx_auth_token()
        client_record = main_order.client_record
        client_profile = client_record.profile
        address = client_profile.get('address', {})
        # if not client_record.pro_rx_id:
        #     patient_id = create_patient_on_perfect_rx(client_record, auth_token)
        #     client_record.pro_rx_id = patient_id
        #     db.session.commit()

        if main_order.child_orders.count() == 2:
            order_plan = 3
        elif main_order.child_orders.count() == 8:
            order_plan = 9
        elif main_order.child_orders.count() == 5:
            order_plan = 6
        elif main_order.child_orders.count() == 0:
            order_plan = 1
        else:
            count = count + 1
        print(main_order.child_orders.count())
        order_details = prepare_orders_dict_new(main_order, order_plan)
        print(order_details)
        prescriptions = defaultdict(lambda: {'vial_size': None, 'dose': None, 'concentration': None, 'units': None, 'quantity': 0})
        for order in order_details:
            key = (order['vial_size'], order['dose'])
            prescriptions[key]['concentration'] = order['concentration']
            prescriptions[key]['units'] = order['units']
            prescriptions[key]['vial_size'] = order['vial_size']
            prescriptions[key]['dose'] = order['dose']
            prescriptions[key]['quantity'] += 1
        prescription_ready = []
        for prescription in prescriptions.values():
            units = prescription['units']
            quantity = prescription['quantity']
            concentration = prescription['concentration']
            prescription_detail = {
                "description": main_order.medication,
                "strength": str(concentration),
                "directions": f"INJECT {units} UNITS WEEKLY",
                "quantity": quantity,
                "totalRefills": 0,
                "transferDetails": {
                    "toPharmacy": {
                        "pharmacyAddress": {
                        "addressLine1": "1010 W MADISON ST",
                        "addressCity": "WASHINGTON",
                        "addressState": "IA",
                        "addressZip": "52353"
                    },
                        "phoneNumber": "(844) 597-6278",
                        "dea": "FS5291997",
                        "name": "SmartScripts Pharmacy",
                        "npi": "1992186969"
                    },
                    "writtenDate": main_order.order_date.strftime('%Y-%m-%dT%H:%M:%SZ')
                },
                "prescribedBy": {
                    "npi": "1780991869",
                    "dea": "FC2273275",
                    "title": "Dr.",
                    "firstName": "MICHEL",
                    "lastName": "CHOUEIRI",
                    "phoneNumber": "618-332-2777",
                    "address": {
                        "addressLine1": "7660H Fay Ave Suite 504",
                        "addressCity": "La Jolla",
                        "addressState": "CA",
                        "addressZip": "92037"
                    }
                }
            }
            prescription_ready.append(prescription_detail)

        payload = json.dumps({
            "externalPatientId": get_client_id_as_per_env(client_record.id),
            "referenceId": str(main_order.id),
            "smartscriptsPatientId": client_pro_rx_id_as_per_env(client_record),
            "fulfillmentDetails": {
                "shippingAddress": {
                    "addressLine1": address.get('street', 'N/A'),
                    "addressLine2": address.get('locality', 'N/A'),
                    "addressCity": address.get('locality', 'N/A'),
                    "addressState": address.get('region', 'N/A'),
                    "addressZip": address.get('postalCode', 'N/A')
                }
            },
            "practice": {
                "practiceId": "159febcf-c00e-449f-91b6-0fa74af480f6"
            },
            "prescriptions": prescription_ready
        })
        # headers = {
        #     'Authorization': f'Bearer {auth_token}',
        #     'Content-Type': 'application/json'
        # }
        # conn = http.client.HTTPSConnection(prefect_rx_client_url)
        # conn.request("POST", "/v1/prescriptions/transmitEScript", payload, headers)
        # res = conn.getresponse()
        print(payload)
        print("-" * 100)
        # if res.code == 201:
        #     data = res.read()
        #     main_order.added_to_sheet = True
        #     for order in main_order.child_orders:
        #         order.added_to_sheet = True
        #     db.session.commit()
        #     print("Response from API:", data.decode("utf-8"))
    except Exception as e:
        print(f"An error occurred while placing the client order: {e}")


def placed_client_order(form_request, main_order):
    try:
        auth_token = refresh_perfect_rx_auth_token()
        client_record = form_request.client_record
        client_profile = client_record.profile
        address = client_profile.get('address', {})
        if not client_record.pro_rx_id:
            patient_id = create_patient_on_perfect_rx(client_record, auth_token)
            client_record.pro_rx_id = patient_id
            db.session.commit()

        order_plan = PLAN_MAP.get(form_request.package.plan)
        order_details = prepare_orders_dict(form_request, order_plan)
        prescriptions = defaultdict(lambda: {'vial_size': None, 'dose': None, 'concentration': None, 'units': None, 'quantity': 0})
        for order in order_details:
            key = (order['vial_size'], order['dose'])
            prescriptions[key]['concentration'] = order['concentration']
            prescriptions[key]['units'] = order['units']
            prescriptions[key]['vial_size'] = order['vial_size']
            prescriptions[key]['dose'] = order['dose']
            prescriptions[key]['quantity'] += 1
        prescription_ready = []
        for prescription in prescriptions.values():
            units = prescription['units']
            quantity = prescription['quantity']
            concentration = prescription['concentration']
            prescription_detail = {
                "description": form_request.medication,
                "strength": str(concentration),
                "directions": f"INJECT {units} UNITS WEEKLY",
                "quantity": quantity,
                "totalRefills": 0,
                "transferDetails": {
                    "toPharmacy": {
                        "pharmacyAddress": {
                        "addressLine1": "1010 W MADISON ST",
                        "addressCity": "WASHINGTON",
                        "addressState": "IA",
                        "addressZip": "52353"
                    },
                        "phoneNumber": "(844) 597-6278",
                        "dea": "FS5291997",
                        "name": "SmartScripts Pharmacy",
                        "npi": "1992186969"
                    },
                    "writtenDate": form_request.reviewed_at.date().strftime('%Y-%m-%dT%H:%M:%SZ')
                },
                "prescribedBy": {
                    "npi": "1780991869",
                    "dea": "FC2273275",
                    "title": "Dr.",
                    "firstName": "MICHEL",
                    "lastName": "CHOUEIRI",
                    "phoneNumber": "618-332-2777",
                    "address": {
                        "addressLine1": "7660H Fay Ave Suite 504",
                        "addressCity": "La Jolla",
                        "addressState": "CA",
                        "addressZip": "92037"
                    }
                }
            }
            prescription_ready.append(prescription_detail)

        payload = json.dumps({
            "externalPatientId": get_client_id_as_per_env(client_record.id),
            "referenceId": str(main_order.id),
            "smartscriptsPatientId": client_pro_rx_id_as_per_env(client_record),
            "fulfillmentDetails": {
                "shippingAddress": {
                    "addressLine1": address.get('street', 'N/A'),
                    "addressLine2": address.get('locality', 'N/A'),
                    "addressCity": address.get('locality', 'N/A'),
                    "addressState": address.get('region', 'N/A'),
                    "addressZip": address.get('postalCode', 'N/A')
                }
            },
            "practice": {
                "practiceId": "159febcf-c00e-449f-91b6-0fa74af480f6"
            },
            "prescriptions": prescription_ready
        })
        headers = {
            'Authorization': f'Bearer {auth_token}',
            'Content-Type': 'application/json'
        }
        conn = http.client.HTTPSConnection(prefect_rx_client_url)
        conn.request("POST", "/v1/prescriptions/transmitEScript", payload, headers)
        res = conn.getresponse()
        print(payload)
        if res.code == 201:
            data = res.read()
            main_order.added_to_sheet = True
            for order in main_order.child_orders:
                order.added_to_sheet = True
            db.session.commit()
            print("Response from API:", data.decode("utf-8"))
    except Exception as e:
        print(f"An error occurred while placing the client order: {e}")
