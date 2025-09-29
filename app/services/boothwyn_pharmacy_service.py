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
from app.helpers.manual_order_helper import prepare_manual_orders_dict, prepare_manual_orders_dict_boothwyn

def process_order(dose_dict, medication, pharmacy_name, plan_duration, goals):
    aggregated_data = defaultdict(lambda: {"units": None, "vial_size": None, "concentration": None, "quantity": 0})
    total_vials = 0
    has_high_dose = False
    for dose_data in dose_dict:
        dose = dose_data["dose"]
        aggregated_data[dose]["units"] = dose_data["units"]
        aggregated_data[dose]["vial_size"] = dose_data["vial_size"]
        aggregated_data[dose]["concentration"] = dose_data["concentration"]
        aggregated_data[dose]["sku"] = dose_data["sku"]
        aggregated_data[dose]["quantity"] += int(dose_data["quantity"])
        total_vials += int(dose_data["quantity"])
    orders = []
    count = 0
    for dose, data in aggregated_data.items():
        count += 1
        units = data["units"]
        vial_size = data["vial_size"]
        concentration = data["concentration"]
        quantity = data["quantity"]
        sku = data["sku"]
        drug_name = f"{medication.upper()} {vial_size}ML"
        directions = (
            f"VIAL {count}: INJECT {float(units) / 100:.2f} ML = {dose}MG ({units} UNITS) SUBCUTANEOUSLY EACH WEEK. DISCARD VIAL 28 DAYS AFTER FIRST USE"
        )
        notes = f"{quantity} {drug_name} {'vials' if quantity > 1 else 'vial'} at {dose} mg weekly, Complete Order - {plan_duration} month plan {goals}"
        order = {
            "sku": sku,
            "mod": None,
            "amount": quantity,
            "unit": "vial",
            "daysSupply": 30*quantity,
            "instructions": directions,
            "notes": notes
        }
        print(order)
        orders.append(order)
    return orders

def get_gender(client_profile):
    gender_identity = client_profile.get('genderIdentity', '').lower()
    gender_parts = {part.strip() for part in gender_identity.split("/")}
    if gender_parts & {'woman', 'girl'}:
        return 'F'
    else:
        return 'M'

def get_client_record_as_per_env(client_record):
    if Config.is_production():
        return client_record
    return ClientRecord.query.get("6662b77639380a84857ab759")

def headers_for_api():
    gateway_url = os.getenv("BOOTHWYN_PHARMACY_URL")
    headers = {
      'x-functions-key': os.getenv("BOOTHWYN_PHARMACY_KEY"),
      'Content-Type': 'application/json'
    }
    conn = http.client.HTTPSConnection(gateway_url)
    return headers, conn, gateway_url

def delete_order_from_pharmacy(case_id):
    headers, conn, gateway_url = headers_for_api()
    conn.request("DELETE", f"/api/Prescriptions/B2B?caseId={case_id}", '', headers)
    res = conn.getresponse()
    json_data = json.loads(res.read().decode("utf-8"))
    print(json_data)
    if res.status == 200:
        return True, json_data.get('Message')
    else:
        return False, json_data.get('Message')

def send_order_to_pharmacy_boothwyn(main_order_id, order_confirmation=False):
    try:
        main_order = Order.query.get(main_order_id)
        headers, conn, gateway_url = headers_for_api()
        pharmacy_name = main_order.pharmacy
        plan_duration = len(main_order.child_orders.all()) + 1
        medication = main_order.medication.capitalize()
        goals = main_order.goals
        dose_dict = prepare_manual_orders_dict_boothwyn(medication, main_order.initial_dose, plan_duration, goals, pharmacy_name, main_order.order_source)
        order_list = process_order(dose_dict, main_order.medication, pharmacy_name, plan_duration, goals)

        if main_order.pharmacy_order_id:
            raise ValueError("Pharmacy order id is already present.")

        if plan_duration > 3:
            raise ValueError("More than three month order is not accepted by pharmacy.")

        if plan_duration > 1 and not goals:
            raise ValueError("Unable to send this order to pharmacy, please contact dev team or place order manually...")
        client_record = get_client_record_as_per_env(main_order.client_record)
        client_profile = client_record.profile
        address = client_profile.get('address', {})
        dob = client_profile.get('dateOfBirth', None)
        if dob:
            dob = datetime.fromisoformat(dob.replace('Z', '+00:00')).strftime('%m-%d-%Y')
        else:
            dob = client_profile.get('dayOfBirth', None)
            dob = datetime.strptime(dob, '%Y-%m-%d')
            dob = dob.strftime('%m-%d-%Y')

        payload = {
            "caseId": str(main_order.id),
            "program": "",
            "orderType": 1,
            "shippingMethod": 26,
            "patient": {
                "firstName": client_record.first_name,
                "lastName": client_record.last_name,
                "email": client_record.email,
                "phoneNumber": client_record.mobile_phone,
                "dateOfBirth": dob,
                "gender": get_gender(client_profile),
                "address": {
                    "address1": address.get('street', ''),
                    "address2": address.get('unit', ''),
                    "city": address.get('locality', ''),
                    "state": address.get('region', ''),
                    "zipCode": address.get('postalCode', '')
                }
            },
            "allergies": [],
            "medications": [],
            "conditions": [],
            "clinician": {
                "fullName": "MICHEL CHOUEIRI",
                "licenses": [{"type": "npi", "value": "1780991869"}, {"type": "dea", "value": ""}]
            },
            "prescriptions": order_list
        }
        if not order_confirmation:
            return {"preview": True, "order_details": order_list, "address": payload.get('patient', {}).get('address', {}) }, ''
        api_path = os.getenv("BOOTHWYN_PHARMACY_API_PATH")
        payload = json.dumps(payload)
        conn.request("POST", api_path, payload, headers)
        res = conn.getresponse()
        if res.status == 200:
            main_order.pharmacy_order_id = main_order.id
            main_order.order_json = payload
            db.session.commit()
            return True, "Order placed successfully"
        else:
            message = json.loads(res.read().decode("utf-8"))
            return False, message.get('Message', res.read().decode("utf-8"))
    except ValueError as ve:
        raise ve
    except Exception as e:
        return False, f"Error placing order: {e}"