import os
import json
import http.client
from datetime import datetime
from collections import defaultdict
from dotenv import load_dotenv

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
    ABSOLUTE_RX_DOSES_DICT,
    NO_PHARMACY,
    PLAN_MAP,
    LIRAGLUTIDE_H
)


def get_client_record_as_per_env(client_record):
    if Config.is_production():
        return client_record
    return ClientRecord.query.get("6662b77639380a84857ab759")

def get_gender(client_profile):
    gender_identity = client_profile.get('genderIdentity', '').lower()
    gender_parts = {part.strip() for part in gender_identity.split("/")}
    if gender_parts & {'woman', 'girl', 'female'}:
        return 'Female'
    elif gender_parts & {'man', 'boy', 'male'}:
        return 'Male'

def headers_and_connection_absolute():
    conn = http.client.HTTPSConnection(os.getenv("ABSOLUTE_RX_PHARMACY_URL"))
    headers = {
      'Content-Type': 'application/json',
    }
    api_key = os.getenv("ABSOLUTE_RX_PHARMACY_KEY")
    return conn, headers, api_key

def get_patient_from_absolute(pharmacy_id):
    conn, headers, api_key = headers_and_connection_absolute()
    conn.request("GET", f"/api/clinics/patients/{pharmacy_id}?api_key={api_key}", '', headers)
    res = conn.getresponse()
    data = json.loads(res.read().decode("utf-8"))
    if res.status == 200 and data.get('data', {}).get('id'):
        return True, data.get('data', {}).get('id')
    else:
        return False, ""

def mobile_number_validator(client_record):
    digits = ''.join(filter(str.isdigit, client_record.mobile_phone))
    if not len(digits) == 10:
        raise ValueError("Invalid mobile phone number: must be exactly 10 digits. Please update it in Practice Better and sync with the Admin Panel. AbsoluteRx requires a valid 10-digit phone number for processing.")
    return digits

def update_patient_on_pharmacy(client_record):
    client_profile = client_record.profile
    address = client_profile.get('address', {})
    dob = client_profile.get('dateOfBirth', None)
    if dob:
        dob = datetime.fromisoformat(dob.replace('Z', '+00:00')).strftime('%Y-%m-%d')
    else:
        dob = client_profile.get('dayOfBirth', None)
        dob = datetime.strptime(dob, '%Y-%m-%d')

    address = {
        "street": address.get('street', ''),
        "street_2": address.get('unit', ''),
        "city": address.get('locality', ''),
        "state": address.get('region', ''),
        "zip": address.get('postalCode', '')
    }

    payload = json.dumps({
      "first_name": client_record.first_name,
      "middle_name": "",
      "last_name": client_record.last_name,
      "dob": dob,
      "gender": get_gender(client_profile),
      "allergies": [{ "name": "No Known Allergies"}],
      "diseases": [{"name": "No Known Disease/Condition"}],
      "medications": [],
      "email": client_record.email,
      "phone_number": mobile_number_validator(client_record),
      "address": address
    })
    conn, headers, api_key = headers_and_connection_absolute()
    conn.request("PUT", f"/api/clinics/patients/{client_record.absolute_id}?api_key={api_key}", payload, headers)
    res = conn.getresponse()
    if res.status == 200 or res.status == 201:
        data = json.loads(res.read().decode("utf-8"))
        print(f"SUCCESS API RESPONSE --> {data}")
        if data.get('data', {}).get('id'):
            return True, data.get('data', {}).get('id'), address
        else:
            print(f"FAILED API RESPONSE --> {res.read()}")
            return False, "", address
    else:
        print(f"FAILED API RESPONSE --> {res.read()}")
        return False, "", address

def create_patient_on_pharmacy(client_record):
    client_profile = client_record.profile
    address = client_profile.get('address', {})
    dob = client_profile.get('dateOfBirth', None)
    if dob:
        dob = datetime.fromisoformat(dob.replace('Z', '+00:00')).strftime('%Y-%m-%d')
    else:
        dob = client_profile.get('dayOfBirth', None)
        dob = datetime.strptime(dob, '%Y-%m-%d')

    address = {
        "street": address.get('street', ''),
        "street_2": address.get('unit', ''),
        "city": address.get('locality', ''),
        "state": address.get('region', ''),
        "zip": address.get('postalCode', '')
    }

    payload = json.dumps({
      "first_name": client_record.first_name,
      "middle_name": "",
      "last_name": client_record.last_name,
      "dob": dob,
      "gender": get_gender(client_profile),
      "allergies": [{ "name": "No Known Allergies"}],
      "diseases": [{"name": "No Known Disease/Condition"}],
      "medications": [],
      "email": client_record.email,
      "phone_number": mobile_number_validator(client_record),
      "address": address
    })
    conn, headers, api_key = headers_and_connection_absolute()
    conn.request("POST", f"/api/clinics/patients?api_key={api_key}", payload, headers)
    res = conn.getresponse()
    if res.status == 200 or res.status == 201:
        data = json.loads(res.read().decode("utf-8"))
        print(f"SUCCESS API RESPONSE --> {data}")
        if data.get('data', {}).get('id'):
            return True, data.get('data', {}).get('id'), address
        else:
            print(f"FAILED API RESPONSE --> {res.read()}"), address
            return False, ""
    else:
        print(f"FAILED API RESPONSE --> {res.read()}")
        return False, "", address

def process_order(dose_dict, medication, pharmacy_name, plan_duration, goals):
    aggregated_data = defaultdict(lambda: {"units": None, "vial_size": None, "concentration": None, "quantity": 0})
    total_vials = 0
    for dose_data in dose_dict:
        dose = dose_data["dose"]
        aggregated_data[dose]["units"] = dose_data["units"]
        aggregated_data[dose]["vial_size"] = dose_data["vial_size"]
        aggregated_data[dose]["concentration"] = dose_data["concentration"]
        aggregated_data[dose]["sku"] = dose_data["sku"]
        aggregated_data[dose]["quantity"] += int(dose_data["quantity"])
        total_vials += int(dose_data["quantity"])
    orders = []
    vial_index = 1
    for dose, data in aggregated_data.items():
        units = data["units"]
        vial_size = data["vial_size"]
        concentration = data["concentration"]
        quantity = data["quantity"]
        sku = data["sku"]
        drug_name = f"{medication.upper()} {vial_size}ML"

        start_vial = vial_index
        end_vial = vial_index + quantity - 1
        days_supply = 30 * quantity
        if quantity == 1:
            vial_label = f"Vial {start_vial}"
        else:
            vial_label = f"Vial {start_vial}-{end_vial}"
        # directions = (
        #     f"{vial_label}: INJECT {float(units)/100:.2f} ML = {dose} "
        #     f"({units} UNITS) SUBCUTANEOUSLY EACH WEEK ."
        # )
        directions = (
            f"{vial_label}: INJECT {units} UNITS ({dose}MG) SUBCUTANEOUSLY ONCE WEEKLY FOR {days_supply} DAYS."
        )
        order = {
            "sku": sku,
            "quantity": quantity,
            "refills": 0,
            "days_supply": days_supply,
            "sig": directions,
            "medical_necessity": f"{medication} is needed due to poor response or tolerance to brand; offers dosing flexibility."
        }
        orders.append(order)
        vial_index = end_vial + 1
    return orders

def process_child_order_longevity(order):
    dose_dict = ABSOLUTE_RX_DOSES_DICT.get(order.medication, {})
    medication = order.medication
    dose = order.initial_dose

    if order.initial_dose.is_integer():
        dose = int(order.initial_dose)
    dose_dict = dose_dict.get(str(dose), '')
    units = dose_dict.get('units', '')
    if medication.lower() == 'nad+':
        directions = f"Inject 50mg SC twice weekly x4wks. If tolerated, increase to {dose}mg ({units}u) from week 5."
    elif medication.lower() == 'glutathione':
        directions = f"Inject {dose} mg ({units} units) subcutaneously twice weekly."
    elif medication.lower() == 'sermorelin':
        directions = f"Inject {dose} mg ({units} units) subcutaneously at bedtime, 5 nights/week."

    return {
        "sku": dose_dict.get('sku'),
        "quantity": dose_dict.get('quantity'),
        "refills": 0,
        "days_supply": 30,
        "sig": directions,
        "medical_necessity": f"{medication} is needed due to poor response or tolerance to brand; offers dosing flexibility."
    }

def process_order_logevity(main_order):
    order_list = []
    order_list.append(process_child_order_longevity(main_order))
    for order in main_order.child_orders.all():
        order_list.append(process_child_order_longevity(order))
    return order_list

def create_order_on_absolute_rx(main_order_id, order_confirmation=False):
    try:
        main_order = Order.query.get(main_order_id)
        client_record = main_order.client_record

        pharmacy_name = main_order.pharmacy
        plan_duration = len(main_order.child_orders.all()) + 1
        medication = main_order.medication.capitalize()
        goals = main_order.goals

        if main_order.medication.lower() in ['nad+', 'glutathione', 'sermorelin', 'liraglutide']:
            order_list = process_order_logevity(main_order)
        else:
            dose_dict = prepare_manual_orders_dict(medication, main_order.initial_dose, plan_duration, goals, pharmacy_name, main_order.order_source)
            order_list = process_order(dose_dict, main_order.medication, pharmacy_name, plan_duration, goals)

        if main_order.pharmacy_order_id:
            raise ValueError("Pharmacy order id is already present.")

        # if plan_duration == 2:
        #     raise ValueError("Only Month to month, 3 month and 6 month orders are allowed for AbsoluteRx.")

        if plan_duration > 6:
            raise ValueError("More than three month order is not accepted by pharmacy.")

        # if plan_duration > 1 and not goals:
        #     raise ValueError("Unable to send this order to pharmacy, please contact dev team or place order manually...")

        client_record = get_client_record_as_per_env(client_record)
        if client_record.absolute_id:
            status, absolute_id, address = update_patient_on_pharmacy(client_record)
            if not status:
                return False, "Something went wrong with AbsoluteRx apis"
        else:
            status, absolute_id, address = create_patient_on_pharmacy(client_record)
            client_record.absolute_id = absolute_id
            db.session.commit()
            if not status:
                return False, "Something went wrong with AbsoluteRx apis"

        memo_msg = get_memo_desc(medication.lower())
        payload = json.dumps({
          "patient_id": client_record.absolute_id,
          "physician_id": "3780",
          "ship_to_clinic": "0",
          "service_type": "two_day",
          "signature_required": "0",
          "memo": memo_msg,
          "external_id": str(main_order.id),
          "products": order_list
        })

        if not order_confirmation:
            return {"preview": True, "order_details": order_list, "address": address | {"msg": memo_msg}}, ''
        conn, headers, api_key = headers_and_connection_absolute()
        conn.request("POST", f"/api/clinics/orders?api_key={api_key}", payload, headers)
        res = conn.getresponse()
        if res.status == 200 or res.status == 201:
            data = json.loads(res.read().decode("utf-8"))
            main_order.pharmacy_order_id = data.get('data', {}).get('number')
            main_order.order_json = payload
            db.session.commit()
            return True, "Order placed successfully"
        else:
            data = json.loads(res.read().decode("utf-8"))
            return False, data.get("error", "Something went wrong with AbsoluteRx apis.")

    except ValueError as ve:
        return False, f"Error placing order: {ve}"
    except Exception as e:
        return False, f"Error placing order: {e}"

def get_memo_desc(medication_name):
    if medication_name == "semaglutide":
        memo = "Semaglutide order – ensure cold chain handling. Patient prefers discreet packaging."  # Semaglutide
    elif medication_name == "tirzepatide":
        memo = "Tirzepatide – handle with temperature control. Please prioritize timely delivery."  # Tirzepatide
    elif medication_name == "liraglutide":
        memo = "Liraglutide – refrigerate during transit. Deliver before the weekend if possible."  # Liraglutide
    elif medication_name in ["sermorelin", "glutathione", "nad+"]:
        memo = "Temperature-sensitive. Deliver directly to patient address."  # Longevity Orders
    elif medication_name == "semaglutide-glycine":
        memo = "Semaglutide-Glycine compound – ensure cold chain handling. Label clearly for patient use."  # Semaglutide-Glycine
    elif medication_name == "semaglutide-nad+":
        memo = "Semaglutide-NAD+ – temperature-controlled shipment. Verify compound labeling accuracy."  # Semaglutide-NAD+
    elif medication_name == "tirzepatide-glycine":
        memo = "Tirzepatide-Glycine – deliver with temperature sensitivity. Ensure secure packaging."  # Tirzepatide-Glycine
    elif medication_name == "tirzepatide-nad+":
        memo = "Tirzepatide-NAD+ – store cold and confirm compound identification before dispatch."  # Tirzepatide-NAD+
    elif medication_name == "tirzepatide-methylcobalamin":
        memo = "Tirzepatide-Methylcobalamin – handle with temperature control. Please prioritize timely delivery." # Tirzepatide-Methylcobalamin
    elif medication_name == "semaglutide-methylcobalamin":
        memo = "Semaglutide-Methylcobalamin – handle with temperature control. Please prioritize timely delivery." # Tirzepatide-Methylcobalamin
    else:
        memo = "Standard handling – no special instructions provided."  # Default
    return memo

def delete_order_from_absolute_rx(order_id):
    try:
        conn, headers, api_key = headers_and_connection_absolute()
        conn.request("DELETE", f"/api/clinics/orders/{order_id}?api_key={api_key}", '', {})
        res = conn.getresponse()
        if res.status == 200:
            data = res.read()
            print(data.decode("utf-8"))
            return True, "Order deleted successfully."
        else:
            return False, "Might be some issue with absolute rx."
    except ValueError as ve:
        return False, f"Error deleting(cancelling) order: {ve}"
    except Exception as e:
        return False, f"Error deleting(cancelling) order: {e}"