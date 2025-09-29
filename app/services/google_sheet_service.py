import json
import os
import re
import gspread
from datetime import datetime
from oauth2client.service_account import ServiceAccountCredentials
from dotenv import load_dotenv
from sqlalchemy import func, and_
from app.models import Order, ClientRecord, PbPackage, FormRequest
from app.database import db
from app.helpers.time_zone_helper import parse_order_datetime
from config import settings, Config
from app.services.practice_better_service import create_one_time_client_package, create_one_time_payment_plan, get_pb_client_payment_plans
import time

load_dotenv()
COUNTRY_CODE=os.getenv("COUNTRY_CODE")
ORDER_SHEET_NAME=os.getenv("ORDER_SHEET_NAME")
KNOWLEDGE_SHEET_NAME=os.getenv("KNOWLEDGE_SHEET_NAME")
GOOGLE_SERVICE_ACCOUNT_JSON=os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
GOOGLE_SERVICE_ACCOUNT_JSON=json.loads(GOOGLE_SERVICE_ACCOUNT_JSON)

scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_dict(GOOGLE_SERVICE_ACCOUNT_JSON, scope)
client = gspread.authorize(creds)

INITIAL_DOSE_COLUMNS = [
    'SEMA - 0.25MG', 'SEMA - 0.5MG', 'SEMA - 1MG',
    'SEMA - 1.7MG', 'SEMA - 2.4MG', 'TIRZEP - 2.5MG',
    'TIRZEP - 5MG', 'TIRZEP - 7.5MG', 'TIRZEP - 10MG',
    'TIRZEP - 12.5MG', 'TIRZEP - 15MG'
]

REQUIRED_COLUMNS = [
    'order_date',
    'medication',
    'initial_dose',
    'units',
    'tracking_number',
    'pharmacy'
]

SHEET_STATUSES = {
    'AWAITING UPS PICKUP': 'Awaiting UPS Pickup',
    'ON THE WAY': 'On the Way',
    'CANCELED': 'Canceled',
    'DELIVERED': 'Delivered'
}

def get_customer_order_from_sheet(email):
    return filtered_data_from_sheets(email, "orders_data")

def get_customer_order_from_sheet_string(order):
    if not order:
        return ""
    formatted_string = "\n".join(
        [f"{column.replace('_', ' ').title()}: {getattr(order, column)}" for column in REQUIRED_COLUMNS]
    )
    final_message = f"--- Order Start ---\n{formatted_string}\n"
    if order.tracking_number:
        final_message += "\nPlease use the following tracking information to check the delivery status of your order with UPS or FedEx.\n--- Order End ---"
    else:
        final_message += "\nIf your order lacks a tracking number, it may still be processing or the payment could be late. Our team can help.\n--- Order End ---"
    return final_message

def filtered_data_from_sheets(email, redis_key):
    data = settings.REDIS_CLIENT.get("orders_data")
    if data is None:
        return []
    try:
        records = json.loads(data)
    except json.JSONDecodeError:
        return []
    email = email.lower().strip()
    filtered_records = [
        record for record in records
        if 'EMAIL ADDRESS' in record and record['EMAIL ADDRESS'].lower().strip() == email
    ]
    return filtered_records

def get_order_sheet_client():
    spreadsheet = client.open(ORDER_SHEET_NAME)
    worksheet = spreadsheet.get_worksheet(0)
    headers = worksheet.row_values(1)
    headers = list(filter(None, headers))
    return worksheet, headers

def get_client_details_sheet():
    spreadsheet = client.open("Megan's Review")
    worksheet = spreadsheet.get_worksheet(2)
    headers = worksheet.row_values(1)
    headers = list(filter(None, headers))
    return worksheet, headers

def get_zepbound_order_sheet_client():
    spreadsheet = client.open("You Got This For Insurance and Zepbound")
    worksheet = spreadsheet.get_worksheet(1)
    headers = worksheet.row_values(1)
    headers = list(filter(None, headers))
    return worksheet, headers

def get_insurance_order_sheet_client():
    spreadsheet = client.open("YGT - Insurance Only")
    worksheet = spreadsheet.get_worksheet(1)
    headers = worksheet.row_values(1)
    headers = list(filter(None, headers))
    return worksheet, headers

def update_ygt_insurance_sheet(form_id, data_dict):
    try:
        form_request = FormRequest.query.filter_by(form_request_id=form_id).first()
        form_link = f"https://my.practicebetter.io/#/p/clients/{form_request.client_record_id}/forms/{form_id}"
        spreadsheet = client.open("YGT - Insurance Only")
        worksheet = spreadsheet.get_worksheet(1)
        headers = [h.strip() for h in worksheet.row_values(1) if h.strip()]
        form_cell = worksheet.find(form_link)
        if form_cell:
            row = form_cell.row
            updates = []
            for column_header, value in data_dict.items():
                if column_header in headers:
                    col_index = headers.index(column_header) + 1
                    updates.append((row, col_index, value))
                else:
                    print(f"Column header '{column_header}' not found in the sheet.")
            for row, col, value in updates:
                worksheet.update_cell(row, col, value)  # Consider batching for performance
            print(f"Updated row {row} for {form_id} with data: {data_dict}")
            return True
        else:
            print(f"Form ID {form_id} not found in sheet.")
            return False
    except Exception as e:
        print(f"Error updating sheet: {e}")
        return False

def get_longevity_order_sheet_client():
    spreadsheet = client.open("You Got This For Insurance and Zepbound")
    worksheet = spreadsheet.get_worksheet(2)
    headers = worksheet.row_values(1)
    headers = list(filter(None, headers))
    return worksheet, headers

def knowledge_base_spreadsheet():
    return client.open(KNOWLEDGE_SHEET_NAME)


def extract_float(item):
    if isinstance(item, (int, float)):
        return float(item)
    elif isinstance(item, str):
        match = re.search(r'\d*\.?\d+', item)
        if match:
            return float(match.group())
    return 0.0

def extract_values(column_name):
    match = re.search(r'(\d+\.?\d*)MG', column_name)
    if match:
        mg_value = match.groups()
        return float(mg_value[0])
    return None, None

def get_orders(order_data, pharmacy):
    from app.helpers.order_helper import HALLANDALE_DOSES_DICT, BOOTHWYN_DOSES_DICT, NO_PHARMACY
    medication = order_data.get('NAME OF MEDICATION').capitalize()
    print(f"Pharmacy --> {pharmacy}")
    print(f"Medication --> {medication}")
    print(f"Sheet Data --> {order_data}")
    if pharmacy == "Hallandale":
        DOSES_DICT = HALLANDALE_DOSES_DICT
    elif pharmacy == "Boothwyn":
        DOSES_DICT= BOOTHWYN_DOSES_DICT
    else:
        DOSES_DICT = NO_PHARMACY
    doses = []
    for column in INITIAL_DOSE_COLUMNS:
        dose_value = order_data.get(column)
        if dose_value and isinstance(dose_value, (int, float)) and dose_value > 0:  # Check if it's a positive number
            mg_value = extract_values(column)
            if mg_value.is_integer():
                mg_value = int(mg_value)
            if mg_value is not None:
                for _ in range(int(dose_value)):
                    vial_size = DOSES_DICT.get(medication, {}).get(str(mg_value)).get('vial_size')
                    units_value = DOSES_DICT.get(medication, {}).get(str(mg_value)).get('units')
                    doses.append({"mg_value": mg_value, "units_value": units_value, "vial_size": vial_size})
    return doses if doses else []

def order_status(order_data):
    status = order_data.get('STATUS')
    return status if status else 'Pending'

def order_ups_status(order_data):
    status = order_data.get('STATUS')
    ups_status = SHEET_STATUSES.get(status, '')
    print(ups_status)
    return ups_status if ups_status else 'Pending'

def update_status_in_sheet(tracking_number, ups_status):
    spreadsheet = client.open(ORDER_SHEET_NAME)
    worksheet = spreadsheet.get_worksheet(0)
    headers = worksheet.row_values(1)
    tracking_column_index = headers.index("TRACKING") + 1
    ups_status_column_index = headers.index("UPS STATUS") + 1
    cell = worksheet.find(tracking_number)
    if cell:
        worksheet.update_cell(cell.row, ups_status_column_index, ups_status)
        print(f"Updated UPS STATUS for tracking number {tracking_number} to {ups_status}")
    else:
        print(f"Tracking number {tracking_number} not found.")

def update_ic_details(pb_client_id, header):
    spreadsheet = client.open("Checkpoint sheet")
    worksheet = spreadsheet.worksheet("Bot (video IC/ follow ups)")
    headers = worksheet.row_values(1)
    header_column_index = headers.index(header) + 1
    client_record = ClientRecord.query.get(pb_client_id)
    cell = worksheet.find(client_record.email)
    if cell:
        worksheet.update_cell(cell.row, header_column_index, 'Yes')
        print(f"Updated {header} to Yes")
    else:
        print(f"Tracking number {header} not found.")

def sync_orders_tracking_number_with_db():
    emails_not_found = []
    spreadsheet = client.open(ORDER_SHEET_NAME)
    worksheet = spreadsheet.get_worksheet(1)
    headers = worksheet.row_values(1)
    headers = list(filter(None, headers))
    orders = worksheet.get_all_records(expected_headers=headers)
    start_row = 1809
    count = 0
    for order_data in orders[start_row:]:
        email = order_data.get("EMAIL ADDRESS", "").lower().strip()
        order_date = order_data.get("DATE OF ORDER", "")
        order_pharmacy = order_data.get("Pharmacy")

        if order_pharmacy != "redrock":
            continue

        if (not email or not order_date):
            print(f"Missing email or Order Date in order data count -- {count}")
            continue

        order_date = datetime.strptime(order_date, "%m/%d/%Y")
        client_record = ClientRecord.query.filter_by(email=email).first()
        if client_record:
            print(f"{client_record.email} -- {client_record.id}")
            count += 1
            print(f"COUNT --> {count}")
            print(f"Email --> {email}")
            print(f"Order Date --> {order_date}")
            main_order = Order.query.filter(
                Order.client_record_id == client_record.id,
                func.date(Order.order_date) == order_date,
                Order.parent_order_id.is_(None)
            ).first()
            tracking_number = str(order_data.get("TRACKING")).strip()
            fedx_status = order_data.get("FEDEX STATUS").strip()
            if main_order and fedx_status:
                main_order.ups_status = fedx_status
                main_order.status = fedx_status
                child_orders = Order.query.filter(Order.parent_order_id == main_order.id).all()
                for child_order in child_orders:
                    child_order.status = fedx_status
                    child_order.ups_status = fedx_status
                db.session.commit()
                print("Updated existing orders for tracking status")
            if (main_order and tracking_number) and not main_order.tracking_number:
                print(f"Processed Tracking Number --> {tracking_number}")
                main_order.tracking_number = tracking_number
                child_orders = Order.query.filter(Order.parent_order_id == main_order.id).all()
                for child_order in child_orders:
                    child_order.tracking_number = tracking_number
                db.session.commit()
                print("Updated existing orders for tracking number")
        else:
            emails_not_found.append(email)
            print(f"ClientRecord is not found - {email}")
        print("-" * 100)
    print(f"Email that are not found in PB -->", emails_not_found)

def sync_orders_with_db():
    from app.helpers.order_helper import is_ups_tracking_number, get_pharmacy_by_state
    emails_not_found = []
    spreadsheet = client.open(ORDER_SHEET_NAME)
    worksheet = spreadsheet.get_worksheet(0)
    headers = worksheet.row_values(1)
    headers = list(filter(None, headers))
    orders = worksheet.get_all_records(expected_headers=headers)
    count = 0
    for order_data in orders:
        email = order_data.get("EMAIL ADDRESS", "").lower().strip()
        order_date = datetime.strptime(order_data.get("DATE OF ORDER", ""), "%m/%d/%Y")
        client_record = ClientRecord.query.filter_by(email=email).first()
        if client_record:
            print(f"{client_record.email} -- {client_record.id}")
            count += 1
            pharmacy = get_pharmacy_by_state(client_record)
            order_items = get_orders(order_data, pharmacy)
            print(f"COUNT --> {count}")
            print(order_items)
            main_order = Order.query.filter(
                Order.client_record_id == client_record.id,
                func.date(Order.order_date) == order_date,
                Order.parent_order_id.is_(None)
            ).first()

            if not order_items:
                print("continue, continue")
                continue

            tracking_number = order_data.get("TRACKING").strip()
            print(f"Sheet TRACKING --> {tracking_number}")
            # tracking_number = is_ups_tracking_number(tracking_number)
            print(f"Processed Tracking Number --> {tracking_number}")

            if main_order and main_order.tracking_number:
                # main_order.status = order_status(order_data)
                main_order.tracking_number = tracking_number
                # # main_order.added_to_sheet = True

                # ups_status = main_order.ups_status
                # if tracking_number and ups_status == 'Pending':
                #     main_order.ups_status = "Label Created"

                child_orders = Order.query.filter(Order.parent_order_id == main_order.id).all()
                for child_order in child_orders:
                    # child_order.status = order_status(order_data)
                    child_order.tracking_number = tracking_number
                    # child_order.added_to_sheet = True

                    # if tracking_number and ups_status == 'Pending':
                    #     child_order.ups_status = "Label Created"

                db.session.commit()
                print("Updated existing orders.")
            else:
                print(f"Creating order, {order_items}")
                main_order = Order(
                    client_record_id=client_record.id,
                    order_date=order_date,
                    vial_size=order_items[0].get("vial_size"),
                    initial_dose=order_items[0].get("mg_value"),
                    tracking_number=tracking_number,
                    status=order_status(order_data),
                    pharmacy=pharmacy,
                    medication=order_data.get("NAME OF MEDICATION", ""),
                    shipping_carrier=order_data.get('shipping_carrier', ""),
                    units=order_items[0].get("units_value"),
                    order_source="Sheet - Manual",
                    added_to_sheet=True,
                    order_json=order_data,
                )
                db.session.add(main_order)
                db.session.commit()
                for item in order_items[1:]:
                    child_order = Order(
                        client_record_id=client_record.id,
                        order_date=order_date,
                        vial_size=item.get("vial_size"),
                        initial_dose=item.get("mg_value"),
                        tracking_number=tracking_number,
                        status=order_status(order_data),
                        pharmacy=pharmacy,
                        medication=order_data.get("NAME OF MEDICATION", ""),
                        shipping_carrier=order_data.get('shipping_carrier', ""),
                        units=item.get("units_value"),
                        order_source="Sheet - Manual",
                        added_to_sheet=True,
                        order_json=order_data,
                        parent_order_id=main_order.id
                    )
                    db.session.add(child_order)

                    if main_order.reference_order_ids is None:
                        main_order.reference_order_ids = []
                    main_order.reference_order_ids.append(child_order.id)
                    db.session.commit()
                print("Created new orders.")
        else:
            emails_not_found.append(email)
            print(f"ClientRecord is not found - {email}")
        print("-" * 100)
    print(f"Email that are not found in PB -->", emails_not_found)


def create_package_and_payment_plan_from_sheet(sheet_name, sheet_tab):
    try:
        sheet = client.open(sheet_name).worksheet(sheet_tab)

        rows = sheet.get_all_records()

        for i, row in enumerate(rows, start=2):
            time.sleep(4)
            client_email = row.get("Email")
            package_plan_date_str = row.get("PP plan date")
            amount = row.get("amount")

            if not client_email or not package_plan_date_str or not amount:
                print(f"Missing data in row: {row}")
                raise

            try:

                date_obj = datetime.strptime(package_plan_date_str, "%m/%d/%Y")
                package_plan_date = date_obj.replace(hour=14, minute=0, second=0, microsecond=0)
                current_date = datetime.now().replace(hour=23, minute=59, second=59, microsecond=0)
                if package_plan_date < current_date:
                    package_plan_date = datetime(2025, 1, 11, 14, 0, 0)

            except ValueError:
                print(f"Invalid date format in row: {row}")
                raise

            client_record = ClientRecord.query.filter_by(email=client_email).first()
            if not client_record:
                print(f"Client record not found for email: {client_email}")
                raise

            pb_client_packages = client_record.pb_client_packages

            if not pb_client_packages:
                print(f'Error: Client {client_email} doesnt have payment plan, skipping creting new plan....')
                continue


                # latest_order = sorted(
                #     client_record.orders,
                #     key=lambda order: order.created_at,
                #     reverse=True,
                # )[0]
                # medication = latest_order.medication.capitalize()
                # pb_package = (
                #     db.session.query(PbPackage)
                #     .filter(
                #         and_(
                #             PbPackage.name.ilike(f"%{medication}%"),
                #             PbPackage.name.ilike("%month to month%"),
                #         )
                #     )
                #     .first()
                # )

                # data_pb_package = pb_package.package_meta_data
                # package_notes = f"{pb_package.name}"
                # pb_package_name = pb_package.name

                # print("Creating client package...")
                # status, client_package = create_one_time_client_package(
                #     client_record.id, data_pb_package, package_notes, datetime.utcnow()
                # )

                # if not status:
                #     print(f"Failed to create client package for email: {client_email}")
                #     raise
                # else:
                #     package_created_column = list(row.keys()).index("Package_created") + 1
                #     sheet.update_cell(i, package_created_column, "Yes")
                #     print(f'Package created for client: {client_email}')

            else:
                pb_client_package = pb_client_packages[0]
                package_id = pb_client_package.pb_client_package_id
                # pb_package = pb_client_package.pb_package
                # if not pb_package:
                #     print(f'Error: Client {client_email} has no pb package associated with client package, skipping creating payment plan..')
                #     continue

                pb_package_name = pb_client_package.name



            # check current payment plan
            client_payment_plans, has_more = get_pb_client_payment_plans(client_record.id)
            plan = client_payment_plans[0] if client_payment_plans else {}
            current_plan_name  = plan.get('name')
            if current_plan_name and 'month to month' in current_plan_name.lower():
                print(f'Error: Client {client_email} already have month to month payment plan, skipping creting new plan....')
                continue


            # create payment plan
            print("Creating payment plan...")
            consultant_id = pb_client_package.pb_client_meta_data.get('consultant', {}).get("id", None)
            start_amount = amount * 12
            status, response = create_one_time_payment_plan(
                client_record,
                package_id,
                pb_package_name,
                package_plan_date,
                consultant_id,
                amount,
                start_amount
            )

            if status:
                payment_plan_created_column = list(row.keys()).index("Payment_Plan_created") + 1
                sheet.update_cell(i, payment_plan_created_column, "Yes")
                print(f'Payment plan created succesfully for  client: {client_email}')

            else:
                print(f'Error in creating payment plan for client: {client_email}')
            

        return "Automation completed for all rows"

    except Exception as e:
        print(f"Error while processing sheet: {e}")
        return False


def cancel_payment_plan_from_sheet(sheet_name, sheet_tab):
    from app.services.practice_better_service import delete_payment_plan
    try:
        sheet = client.open(sheet_name).worksheet(sheet_tab)

        rows = sheet.get_all_records()

        for i, row in enumerate(rows, start=2):
            time.sleep(2)
            client_email = row.get("Email")
            
            client_record = ClientRecord.query.filter_by(email=client_email).first()
            if not client_record:
                print(f"Client record not found for email: {client_email}")
                raise

            # check current payment plan
            client_payment_plans, has_more = get_pb_client_payment_plans(client_record.id)
            plan = client_payment_plans[0] if client_payment_plans else {}
            current_plan_name  = plan.get('name')
            if current_plan_name and 'month to month' in current_plan_name.lower():
                plan_id = plan.get('id')
                status = delete_payment_plan(plan_id)

                if status:
                    payment_plan_created_column = list(row.keys()).index("Payment_Plan_created") + 1
                    sheet.update_cell(i, payment_plan_created_column, "")
                    print(f'Payment plan created succesfully for  client: {client_email}')

                else:
                    print(f'Error in creating payment plan for client: {client_email}')
            

        return "Automation completed for all rows"

    except Exception as e:
        print(f"Error while processing sheet: {e}")
        return False
