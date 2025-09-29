import os
import json
import http.client
from datetime import datetime
from collections import defaultdict
from dotenv import load_dotenv
import math
load_dotenv()
from app.models import ClientRecord, Order
from config import  Config
from app.database import db
from app.helpers.manual_order_helper import prepare_manual_orders_dict

from app.helpers.medication_dose_helper import (
    TIRZEPATIDE_UNITS_MAPPING,
    SEMAGLUTIDE_UNITS_MAPPING,
    HALLANDALE_DOSES_DICT_E,
    HALLANDALE_DOSES_DICT,
    BOOTHWYN_DOSES_DICT,
    BOOTHWYN_DOSES_DICT_VF,
    NO_PHARMACY,
    PLAN_MAP,
    LIRAGLUTIDE_H
)


def get_gender(client_profile):
    gender_identity = client_profile.get('genderIdentity', '').lower()
    gender_parts = {part.strip() for part in gender_identity.split("/")}
    if gender_parts & {'woman', 'girl'}:
        return 'f'
    elif gender_parts & {'man', 'boy'}:
        return 'm'
    else:
        return 'u'

def get_client_record_as_per_env(client_record):
    if Config.is_production():
        return client_record
    return ClientRecord.query.get("6662b77639380a84857ab759")

def calculate_sema_kit(quantity, has_high_dose):
    if has_high_dose:
        return 4
    elif quantity in [1, 2]:
        return 1
    elif quantity in [3, 4, 5]:
        return 2
    elif quantity >= 6:
        return 3
    return 0

def process_order(dose_dict, medication, pharmacy_name, plan_duration, goals):
    aggregated_data = defaultdict(lambda: {"units": None, "vial_size": None, "concentration": None, "quantity": 0})
    total_vials = 0
    has_high_dose = False
    for dose_data in dose_dict:
        dose = dose_data["dose"]
        aggregated_data[dose]["units"] = dose_data["units"]
        aggregated_data[dose]["vial_size"] = dose_data["vial_size"]
        aggregated_data[dose]["concentration"] = dose_data["concentration"]
        aggregated_data[dose]["quantity"] += int(dose_data["quantity"])
        total_vials += int(dose_data["quantity"])
        if dose in [12.5, 15]:
            has_high_dose = True
    orders = []
    count = 0
    for dose, data in aggregated_data.items():
        count += 1
        units = data["units"]
        vial_size = data["vial_size"]
        concentration = data["concentration"]
        quantity = data["quantity"]
        if pharmacy_name == "Hallandale":
            drug_name = f"{medication.upper()} {vial_size}ML"
        elif pharmacy_name == "Vios":
            if medication.capitalize() == "Semaglutide":
                drug_name = f"{medication.upper()}/Cyanocobalamin - {vial_size}ML VIAL, Inj Sol"
            else:
                drug_name = f"{medication.upper()} {concentration} Aqueous Injection Solution, Inj Sol"
        else:
            drug_name = f"{medication.upper()} {concentration}"
        total_vial_size = f"{int(math.floor((dose*quantity*4) * 10) / 10) if math.floor((dose*quantity*4) * 10) / 10 == int(math.floor((dose*quantity*4) * 10) / 10) else math.floor((dose*quantity*4) * 10) / 10}"
        if pharmacy_name == "Hallandale" and goals == "Escalation":
            if quantity > 1 and medication.capitalize() == "Tirzepatide":
                if (count == len(aggregated_data)) and (plan_duration != count):
                    directions = f"Month {count}-{plan_duration}: Use two {vial_size} mL vials per month. Inject {units} units subcutaneously once a week."
                else:
                    directions = f"Month {count}: Use two {vial_size} mL vials. Inject {units} units subcutaneously once a week."
            elif quantity > 1 and medication.capitalize() == "Semaglutide":
                if (count == len(aggregated_data)) and (plan_duration != count):
                    directions = f"Month {count}-{plan_duration}: Use one {vial_size} mL vial per month. Inject {units} units subcutaneously once a week."
                else:
                    directions = f"Month {count}: Use {vial_size} mL vial. Inject {units} units subcutaneously once a week."
            else:
                directions = f"Month {count}: Use {vial_size} mL vial. Inject {units} units subcutaneously once a week."
        elif pharmacy_name == "Hallandale" and medication.capitalize() == "Semaglutide" and dose == 1.7:
            directions = f"Vial {count}: {total_vial_size} mg - Inject 0.68 ml= 1.7mg (68 units on insulin syringe) subcutaneously once weekly"
        else:
            directions = (
                f"Vial {count}: {total_vial_size} mg - INJECT {0.32 if dose == 1.7 else float(units) / 100:.2f} ml = {dose} mg "
                f"({units} units on insulin syringe) subcutaneously once weekly, "
                # f"{quantity} {'vials' if quantity > 1 else 'vial'} at {dose}mg weekly, Complete Order - {plan_duration} month plan {goals}"
            )
        order = {
            "dose": dose,
            "rxType": "new",
            "drugName": drug_name,
            "drugStrength": concentration,
            "drugForm": "INJECTABLE",
            "quantity": quantity,
            "quantityUnits": "VIALS",
            "directions": directions,
            "refills": 0,
            "daysSupply": 30*quantity,
        }
        orders.append(order)
    if pharmacy_name == "Hallandale":
        kits_needed = calculate_sema_kit(total_vials, has_high_dose)
        if kits_needed > 0:
            sema_kit_order = {
                "dose": "N/A",
                "rxType": "new",
                "drugName": "SEMA KIT INSULIN SYRINGE 31G 5/16*1ML, ALCOHOL PADS",
                "drugStrength": "",
                "drugForm": "SUPPLIES",
                "quantity": kits_needed,
                "quantityUnits": "KIT",
                "directions": "USE WITH MEDICATION.",
                "refills": 0,
                "daysSupply": 30 * total_vials
            }
            orders.append(sema_kit_order)
    return orders

def generate_liraglutide_single_line_directions(initial_dose, goals):
    liraglutide_schedule = {
        0.6: [0.6, 1.2, 1.8, 2.4, 3],
        1.2: [1.2, 1.8, 2.4, 3],
        1.8: [1.8, 2.4, 3],
        2.4: [2.4, 3],
        3: [3]
    }
    dose = float(initial_dose)
    if dose.is_integer():
        dose = int(dose)

    goal_text = goals.strip().lower() if goals else ""
    if goal_text == "maintenance":
        schedule = [dose]
    else:
        schedule = liraglutide_schedule.get(dose, [dose])
    parts = []
    for i, val in enumerate(schedule):
        week = f"Week {i+1}" if i < len(schedule) - 1 else "Week {} & onward".format(i+1)
        units = LIRAGLUTIDE_H[str(val)]['units']
        parts.append(f"{week} - {val} mg ({units} units)")
    directions = "Inject subcutaneously once daily: " + ", ".join(parts) + ". Rotate injection sites as recommended."
    return directions


def process_order_logevity(main_order):
    kit = {
        "dose": "N/A",
        "rxType": "new",
        "drugName": "SEMA KIT INSULIN SYRINGE 31G 5/16*1ML, ALCOHOL PADS",
        "drugStrength": "",
        "drugForm": "SUPPLIES",
        "quantity": 1,
        "quantityUnits": "KIT",
        "directions": "USE WITH MEDICATION.",
        "refills": 0,
        "daysSupply": 30
    }
    order_list = []

    if main_order.medication.lower() == "liraglutide":
        quantity = main_order.quantity
        for order in main_order.child_orders.all():
            quantity += order.quantity
        order_list.append(process_child_order_longevity(main_order, quantity))
    else:
        order_list.append(process_child_order_longevity(main_order))
        for order in main_order.child_orders.all():
            order_list.append(process_child_order_longevity(order))
    if main_order.medication.lower() != 'nad+ nasal spray':
        order_list.append(kit)
    return order_list

def process_child_order_longevity(order, quantity = None):
    dose_dict = HALLANDALE_DOSES_DICT.get(order.medication, {})
    medication = order.medication
    dose = order.initial_dose

    if order.initial_dose.is_integer():
        dose = int(order.initial_dose)
    drug_form = "INJECTABLE"
    dose_dict = dose_dict.get(str(dose), '')
    units = dose_dict.get('units', '')
    if medication.lower() == 'nad+':
        directions = f"Inject 50 mg (50 units) subcutaneously twice weekly using an insulin syringe for 4 weeks. If tolerated, you may increase to {dose} mg ({units} units) twice weekly at week 5."
        medication = "NAD+ (NICOTINAMIDE ADENINE DINUCLEOTIDE) 10ML"
    elif medication.lower() == 'glutathione':
        directions = f"Inject {dose} mg ({units} units) subcutaneously twice weekly."
        medication = "GLUTATHIONE 10ML VIAL"
    elif medication.lower() == 'sermorelin':
        directions = f"Inject {dose} mg ({units} units) subcutaneously at bedtime, 5 nights/week."
        medication = "SERMORELIN 10ML"
    elif medication.lower() == 'nad+ nasal spray':
        directions = f"{units} spray per nostril daily."
        medication = "NAD+ (NICOTINAMIDE ADENINE DINUCLEOTIDE) * 100MG/ML NASAL SPRAY"
        drug_form = "Nasal Spray"
    elif medication.lower() == "liraglutide":
        medication = "LIRAGLUTIDE 3ML"
        quantity = quantity * int(dose_dict.get('quantity', ''))
        directions = generate_liraglutide_single_line_directions(dose, order.goals)

    return {
        "dose": dose,
        "rxType": "new",
        "drugName": medication,
        "drugStrength": dose_dict.get('concentration', ''),
        "drugForm": drug_form,
        "quantity": quantity if quantity else dose_dict.get('quantity', ''),
        "quantityUnits": "VIALS",
        "directions": directions,
        "refills": 0,
        "daysSupply": 30
    }

def lifefile_header_and_conn(pharmacy_name):
    if pharmacy_name == "Hallandale":
        creds_str = os.getenv('PHARMACY_HALLANDALE_CREDS')
        header = json.loads(creds_str)
        endpoint = header.pop('HALLANDALE_ENDPOINT', None)
        conn = http.client.HTTPSConnection(endpoint)
    elif pharmacy_name == "Vios":
        creds_str = os.getenv('PHARMACY_VIOS_CREDS')
        header = json.loads(creds_str)
        endpoint = header.pop('VIOS_ENDPOINT', None)
        conn = http.client.HTTPSConnection(endpoint)
    else:
        raise ValueError(f"Unknown pharmacy: {pharmacy_name}")
    return header, conn

def format_error_to_string(error_json):
    try:
        error_type = error_json.get("type", "error").capitalize()
        message = error_json.get("message", "Unknown Error")
        data = error_json.get("data", {})
        if not isinstance(data, dict) or not data:
            return f"{error_type} - {message}"
        error_details = [
            f"{field} - {', '.join(map(str, messages))}"
            for field, messages in data.items()
            if isinstance(messages, (list, tuple)) and messages
        ]
        if error_details:
            return f"{message} - {' | '.join(error_details)}"
        return f"{error_type} - {message}"
    except (AttributeError, TypeError, ValueError) as e:
        return f"Error - Unable to parse error response: {str(e)}"



def placed_client_order_lifefile(main_order_id, order_confirmation=False):
    try:
        main_order = Order.query.get(main_order_id)
        pharmacy_name = main_order.pharmacy
        plan_duration = len(main_order.child_orders.all()) + 1
        medication = main_order.medication.capitalize()
        goals = main_order.goals

        # raise ValueError("Hallandale orders are on temporarily hold.")

        if main_order.pharmacy_order_id:
            raise ValueError("Pharmacy order id is already present.")
        if main_order.medication.lower() == "tirzepatide":
            raise ValueError("Tirzepatide orders are not accepted by pharmacy.")


        if plan_duration > 1 and not goals and  main_order.medication.lower() not in ['nad+', 'nad+ nasal spray', 'glutathione', 'sermorelin', 'liraglutide']:
            raise ValueError("Unable to send this order to pharmacy, please contact dev team or place order manually...")

        if main_order.medication.lower() in ['nad+', 'glutathione', 'sermorelin', 'nad+ nasal spray', 'liraglutide']:
            order_list = process_order_logevity(main_order)
        else:
            dose_dict = prepare_manual_orders_dict(medication, main_order.initial_dose, plan_duration, goals, pharmacy_name)
            order_list = process_order(dose_dict, main_order.medication, pharmacy_name, plan_duration, goals)

        client_record = get_client_record_as_per_env(main_order.client_record)
        client_profile = client_record.profile
        address = client_profile.get('address', {})
        address_send_to_pharamcy = {
            "addressLine1": address.get('street', ''),
            "addressLine2": address.get('unit', ''),
            "city": address.get('locality', ''),
            "state": address.get('region', ''),
            "zipCode": address.get('postalCode', ''),
            "country": address.get('country', '')
        }
        address_send_to_pharamcy_patient = {
            "address1": address.get('street', ''),
            "address2": address.get('unit', ''),
            "city": address.get('locality', ''),
            "state": address.get('region', ''),
            "zip": address.get('postalCode', ''),
            "country": address.get('country', ''),
            "phoneMobile": client_record.mobile_phone,
            "email": client_record.email
        }
        if order_confirmation:
            order_list = list(map(lambda order: {k: v for k, v in order.items() if k != 'dose'}, order_list))
        else:
            return {"preview": True, "order_details": order_list, "address": address_send_to_pharamcy}, ''

        payload = json.dumps({
            "message": {
                "id": str(main_order.id),
                "practiceID": 995587 if pharmacy_name == "Vios" else 1192235,
                "sentTime": datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
            },
            "order": {
                "general": {
                    "referenceId": str(main_order.id),
                    "statusId": "New",
                },
                "practice": {"id": 995587 if pharmacy_name == "Vios" else 1192235},
                "prescriber": {
                    "firstName": "MICHEL",
                    "lastName": "CHOUEIRI",
                    "npi": "1780991869"
                },
                "patient": {
                    "gender": get_gender(client_profile),
                    "lastName": client_record.last_name,
                    "firstName": client_record.first_name,
                    "dateOfBirth": datetime.fromisoformat(client_profile.get('dateOfBirth', '').replace('Z', '+00:00')).strftime('%Y-%m-%d')
                } | address_send_to_pharamcy_patient,
                "shipping": {
                    "recipientType": "patient",
                    "recipientLastName": client_record.last_name,
                    "recipientFirstName": client_record.first_name,
                    "recipientPhone": client_record.mobile_phone,
                    "recipientEmail": client_record.email,
                    "service": 6230
                } | address_send_to_pharamcy,
                "billing": {"payorType": "doc"},
                "rxs": order_list
            }
        })

        headers, conn = lifefile_header_and_conn(pharmacy_name)
        conn.request("POST", "/lfapi/v1/order", payload, headers)
        res = conn.getresponse()
        if res.status == 200:
            json_data = json.loads(res.read().decode("utf-8"))
            main_order.pharmacy_order_id = json_data.get("data", {}).get("orderId", "")
            main_order.order_json = payload
            db.session.commit()
            return True, "Order placed successfully"
        else:
            json_data = json.loads(res.read().decode("utf-8"))
            return False, format_error_to_string(json_data)
    except ValueError as ve:
        raise ve
    except Exception as e:
        return False, f"Error placing order: {e}"
