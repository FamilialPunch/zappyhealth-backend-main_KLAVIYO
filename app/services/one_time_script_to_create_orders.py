import re
import os
import json
import time
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from dotenv import load_dotenv
from datetime import datetime, timedelta

from app.helpers.manual_order_helper import generate_manual_orders
from app.services.lifefile_service import placed_client_order_lifefile
from app.services.boothwyn_pharmacy_service import send_order_to_pharmacy_boothwyn
from app.helpers.medication_dose_helper import STATE_PHARMACY, PLAN_MAP

load_dotenv()
COUNTRY_CODE=os.getenv("COUNTRY_CODE")
ORDER_SHEET_NAME=os.getenv("ORDER_SHEET_NAME")
KNOWLEDGE_SHEET_NAME=os.getenv("KNOWLEDGE_SHEET_NAME")
GOOGLE_SERVICE_ACCOUNT_JSON=os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
GOOGLE_SERVICE_ACCOUNT_JSON=json.loads(GOOGLE_SERVICE_ACCOUNT_JSON)

scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_dict(GOOGLE_SERVICE_ACCOUNT_JSON, scope)
client = gspread.authorize(creds)
order_rows = []
# https://docs.google.com/spreadsheets/d/1c-2T63b4ChA514mBdjs_9fhwIxj0cZQhRhaSQQAq1xY/edit?gid=0#gid=0
# spreadsheet = client.open("Sema VS Tirzepatide Form Answers")
# worksheet = spreadsheet.get_worksheet(0)
# headers = worksheet.row_values(1)
# headers = list(filter(None, headers))
# order_rows = worksheet.get_all_records(expected_headers=headers)

def extract_number_from_dosage(dosage_string):
    pattern = r'(\d*\.?\d+)'
    match = re.search(pattern, dosage_string)
    if match:
        return match.group(1)
    return None

sended_order_email = []
count = 0
for index, order_row in enumerate(order_rows):
    print("Index: ", index)
    if index < 901 or index > 915:
        continue
    first_name = order_row.get('First Name')
    last_name = order_row.get('Last Name')
    email = order_row.get('Email')
    current_status = order_row.get('Approved').lower()
    #print("Approved --> ", current_status)
    if current_status == "placed":
        pass
        #print(f"Order in already placed for {first_name} {last_name} --> {email}")
    elif current_status == "no":
        pass
        #print(f"No need to place order for {first_name} {last_name} --> {email}")
    elif current_status == "yes":
        #print(f"Will place order for {first_name} {last_name} --> {email}")
        # print(order_row)
        medication = order_row.get('Medication').lower()
        if medication == "sema":
            medication = "Semaglutide"
        elif medication == "tirzep":
            medication = "Tirzepatide"
        else:
            print(f"Not able to find the medication from --> {order_row.get('Medication')}")
            continue
        initial_dose = extract_number_from_dosage(order_row.get('Dose'))
        if not initial_dose:
            print(f"Not able to find the initial dose from --> {order_row.get('Dose')}")
            continue
        sheet_goals = order_row.get('Plan')
        if "maintenance" in sheet_goals:
            goals = "Maintenance"
        elif "escalating" in sheet_goals:
            goals = "Escalation"
        else:
            print(f"Not able to find the goal from --> {order_row.get('Plan')}")
            continue
        plan_name = order_row.get('Paid? Package Confirmed')
        if "2-Month" in plan_name:
            plan_name = "2 month"
        elif "3-Month" in plan_name:
            plan_name = "3 month"
        elif "6-Month" in plan_name:
            plan_name = "6 month"
        elif "9-Month" in plan_name:
            plan_name  = "9 month"
        else:
            print(f"Not able to find the plan name from --> {order_row.get('Paid? Package Confirmed')}")
            continue
        count = count + 1
        print(medication, initial_dose, goals, plan_name, email)
        sended_order_email.append(email)
        create_and_send_order_to_pharmacy(email, medication, initial_dose, plan_name, goals)
        time.sleep(2)
    elif current_status == "cancelled":
        pass
        #print(f"Order is cancelled for {first_name} {last_name} --> {email}")
    else:
        pass
        #print(f"Don't know what to do for {first_name} {last_name} --> {email}")
    print("-"*100)

for index, email in enumerate(sended_order_email):
    print("Index--> ", index)
    # if index > 60:
    data_dict = {'Order Status': 'Order Placed'}
    update_row_in_sheet(worksheet, headers, email, data_dict)

def update_row_in_sheet(worksheet, headers, email, data_dict):
    email_cells = worksheet.findall(email)  # Find all cells with the matching email
    if not email_cells:
        print(f"Email {email} not found in the sheet.")
        return
    for email_cell in email_cells:
        row = email_cell.row
        updates = []
        for column_header, value in data_dict.items():
            if column_header in headers:
                col_index = headers.index(column_header) + 1
                updates.append((row, col_index, value))
            else:
                print(f"Column header '{column_header}' not found in the sheet.")
        for row, col, value in updates:
            worksheet.update_cell(row, col, value)
        print(f"Updated row {row} for {email} with data: {data_dict}")

# medication = "Tirzepatide"
# initial_dose = "15"
# plan_name = "9 month"
# goals = "Escalation"
# client_email = "bucshon@gmail.com"

def create_and_send_order_to_pharmacy(client_email, medication, initial_dose, plan_name, goals):
    ## Creating and placing orders on behalf of Megan's account.
    current_user = User.query.filter_by(email="solutions@zappyhealth.com").first()
    print(client_email, medication, initial_dose, plan_name, goals)
    order, message = create_order(client_email, medication, initial_dose, plan_name, goals, current_user)
    print("Message:--> " ,message)
    if order:
        print("Placing order to pharmacy")
        send_order_to_pharmacy(order, current_user)


def create_order(client_email, medication, initial_dose, plan_name, goals, current_user):
    plan_count = PLAN_MAP.get(plan_name)
    client_record = ClientRecord.query.filter_by(email=client_email).first()
    if not client_record:
        return False, "Client record not found"
    profile = client_record.profile
    state_code = profile.get("address", {}).get("region", "")
    available_pharmacy = None
    for pharmacy, states in STATE_PHARMACY.items():
        if state_code in states:
            available_pharmacy = pharmacy
            break
    if not available_pharmacy:
        return False, f"No pharmacy services available for the state {state_code}"
    if plan_name == "9 month" and available_pharmacy != "Hallandale":
        return False, "The 9-month plan is only available for Hallandale pharmacy"
    if plan_count > 3 and available_pharmacy == "Boothwyn":
        return False, "This plan is not available for Boothwyn pharmacy"
    order, order_dict = generate_manual_orders(medication, initial_dose, plan_name, client_record, goals)
    if order:
        order.created_by_user_id = current_user.id
        for child_order in order.child_orders:
            child_order.created_by_user_id = current_user.id
        db.session.commit()
        return order, "Order Created Successfully"
    else:
        return False, "Might be some issue with api's"

def send_order_to_pharmacy(order, current_user):
    pharmacy = order.pharmacy
    if pharmacy == "Boothwyn":
        result = send_order_to_pharmacy_boothwyn(order.id, order_confirmation=True)
    else:
        result = placed_client_order_lifefile(order.id, order_confirmation=True)
    if result:
        order.sended_to_pharmacy_by_user_id = current_user.id
        order.sended_to_pharmacy_at = datetime.utcnow()
        db.session.commit()
        print("Order Sent to pharmacy successfully")
    else:
        print("Might be some issue with api's")