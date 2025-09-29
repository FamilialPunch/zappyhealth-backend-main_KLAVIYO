import csv
import os
import re, json, time
from datetime import datetime, timedelta
from app.database import db
from collections import defaultdict
from app.helpers.order_helper import get_pharmacy_by_state
from app.models import ClientRecord, PbInvoice
from app.workers import send_invoice_email
from app.services import (
    get_client_id_as_per_env,
    headers_and_connection_for_platform,
    send_invoice
)
from app.services import (
    get_order_sheet_client,
    get_session_note,
    create_order_note,
    fetch_tracking_details,
    update_order_note
)

from app.models import Order
from app.database import db
from app.helpers.order_helper import add_order_in_pharmacy_sheet, get_pharmacy_by_state
from app.helpers.medication_dose_helper import (
    HALLANDALE_DOSES_DICT,
    NO_PHARMACY,
    BOOTHWYN_DOSES_DICT,
    PLAN_MAP
)

from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from datetime import datetime
from collections import Counter, defaultdict

plan_pattern = re.compile(r"(?P<medicine>\w+)\s(?P<plan>[\w-]+ plan)\s\$(?P<monthly_cost>\d+)/month, billed as a single \$(?P<total_cost>\d+)")
orders = []
order_dict = []
count = 0
emails_array = []
for row in orders:
    update_to_sheet = {}
    vios = row.get('For residents of AR, KS, MI, MN, or MS, please select the plan you are interested in:').strip()
    hallandale = row.get('For residents of other states (excluding AL and CA), please choose the plan you are interested in:').strip()
    if vios != 'N/A':
        package = vios
    else:
        package = hallandale
    if package == 'N/A':
        print(package, count, "CONTINUE")
        continue
    match = re.search(plan_pattern, package)
    print(package, count)
    print(row.get('First Name ').strip(), row.get('Last Name').strip())
    print(row.get('Email Address').strip())
    print(match.group("medicine"))
    print(match.group("plan"))
    print(match.group("total_cost"))
    email = row.get('Email Address').strip().lower()
    update_to_sheet['medication'] = match.group("medicine")
    update_to_sheet['duration'] = match.group("plan")
    update_to_sheet['plan amount'] = match.group("total_cost")
    client_record = ClientRecord.query.filter_by(email=email).first()
    if client_record:
        pharmacy = get_pharmacy_by_state(client_record)
        if not pharmacy:
            state = client_record.profile.get('address', {}).get('region', '')
            update_to_sheet['Error'] = f"Fix -> No state found to deliver order - {state}"
        paid_invoice = (
            PbInvoice.query.filter(
                PbInvoice.client_record_id == client_record.id,
                PbInvoice.pb_invoice_metadata['invoiceNumber'].astext.like('DSC-%'),
                PbInvoice.status == 'paid'
            ).order_by(PbInvoice.date_created.desc()).first()
        )
        if paid_invoice:
            print(client_record.id)
            start_of_day = datetime(2025, 1, 28)
            end_of_day = start_of_day + timedelta(days=10) - timedelta(seconds=1)
            order = Order.query.filter(
                Order.client_record_id == client_record.id,
                Order.parent_order_id.is_(None),
                Order.order_date >= start_of_day,
                Order.order_date <= end_of_day
            ).first()
            if order:
                update_to_sheet['Order Date'] = order.order_date.strftime("%m/%d/%Y")
            if paid_invoice.status == 'paid':
                amount = paid_invoice.pb_invoice_metadata.get('total')
                update_to_sheet['paid invoice amount'] = amount.get('amount') / 100
                update_to_sheet['paid'] = 'YES'
                update_to_sheet['invoice payment status'] = paid_invoice.status
        else:
            invoice = (
                PbInvoice.query.filter(
                    PbInvoice.client_record_id == client_record.id,
                    PbInvoice.pb_invoice_metadata['invoiceNumber'].astext.like('DSC-%'),
                    # PbInvoice.status == 'paid'
                ).order_by(PbInvoice.date_created.desc()).first()
            )
            if invoice:
                update_to_sheet['invoice payment status'] = invoice.status
    else:
        update_to_sheet['Error'] = "Not Found on PB"
    if emails_array.count(email) > 1:
        update_to_sheet['Duplicate entries'] = 'YES'
    count = count + 1
    print(f"Row number --> {count}")
    print(update_to_sheet)
    # if row.get('Okay to send?') == 'YES' and not row.get('Order Date'):
    if (row.get('invoice payment status') == 'unpaid' and update_to_sheet.get('invoice payment status') == 'paid') or not row.get('invoice payment status'):
        update_row_in_sheet(worksheet, headers, row.get('Email Address'), update_to_sheet)
        time.sleep(10)
    print("-" * 200)
    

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

def update_row_in_sheet(worksheet, headers, email, data_dict):
    email_cell = worksheet.find(email)
    if not email_cell:
        print(f"Email {email} not found in the sheet.")
        return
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
    print(f"Updated row for {email} with data: {data_dict}")

try:
    with open(csv_file_path, mode='r', newline='', encoding='utf-8') as csv_file:
        csv_reader = csv.DictReader(csv_file)
        for row in csv_reader:
            count = count + 1
            vios = row.get('Vios').strip()
            hallandale = row.get('Hallandale').strip()
            if vios != 'N/A':
                package = vios
            else:
                package = hallandale
            if package == 'N/A':
                print(package, count, "CONTINUE")
                continue
            # time.sleep(10)
            match = re.search(plan_pattern, package)
            print(package, count)
            print(row.get('First Name').strip(), row.get('Last Name').strip())
            print(row.get('Email Address').strip())
            print(match.group("medicine"))
            print(match.group("plan"))
            print(match.group("total_cost"))
            email = row.get('Email Address').strip().lower()
            ### create_invoice_email(email, match.group('medicine'), match.group('plan'), match.group('total_cost'))
            print("-" * 200)
except FileNotFoundError:
    print(f"CSV file not found at: {csv_file_path}")
except Exception as e:
    print(f"An error occurred: {e}")


processed_emails = set()
# start_index = 536
count = 0
for row in orders:
    count += 1
    email = row.get('Email Address').strip().lower()
    if email in processed_emails:
        print(f"Duplicate email found: {email}. Skipping row {count}.")
        print("-" * 200)
        continue 
    processed_emails.add(email)
    # if count <= start_index:
    #     continue
    if row.get('invoice payment status'):
        print(f"Invoice is already found for {email} -- Skipping")
        print("-" * 200)
        continue
    vios = row.get('For residents of AR, KS, MI, MN, or MS, please select the plan you are interested in:').strip()
    hallandale = row.get('For residents of other states (excluding AL and CA), please choose the plan you are interested in:').strip()
    if vios != 'N/A':
        package = vios
    else:
        package = hallandale
    if package == 'N/A':
        print(package, count, "CONTINUE")
        print("-" * 200)
        continue
    client_record = ClientRecord.query.filter_by(email=email).first()
    if not client_record:
        print("Not Found on PB")
        print("-" * 200)
        continue
    else:
        print("Found on PB, will creating invoice...")
    if email == "rissaffa@gmail.com":
        continue
    match = re.search(plan_pattern, package)
    print(package, count)
    print(row.get('First Name ').strip(), row.get('Last Name').strip())
    print(email)
    print(match.group("medicine"))
    print(match.group("plan"))
    print(match.group("total_cost"))
    create_invoice_email(email, match.group('medicine'), match.group('plan'), match.group('total_cost'))
    time.sleep(15)
    print("-" * 200)


processed_emails = set()
count = 0
for row in orders:
    count += 1
    email = row.get('Email Address').strip().lower()
    if email == "aglover.sfc@gmail.com":
        print(email)

    if email in processed_emails:
        print(f"Duplicate email found: {email}. Skipping row {count}.")
        continue 
    processed_emails.add(email)
    if count <= start_index:
        continue
    if row.get('invoice payment status'):
        print(f"Invoice is already found for {email} -- Skipping")
        continue
    vios = row.get('For residents of AR, KS, MI, MN, or MS, please select the plan you are interested in:').strip()
    hallandale = row.get('For residents of other states (excluding AL and CA), please choose the plan you are interested in:').strip()
    if vios != 'N/A':
        package = vios
    else:
        package = hallandale
    if package == 'N/A':
        print(package, count, "CONTINUE")
        continue
    match = re.search(plan_pattern, package)
    print(package, count)
    print(row.get('First Name ').strip(), row.get('Last Name').strip())
    print(email)
    print(match.group("medicine"))
    print(match.group("plan"))
    print(match.group("total_cost"))
    # create_invoice_email(email, match.group('medicine'), match.group('plan'), match.group('total_cost'))
    # time.sleep(15)
    print("-" * 200)



def vials_description(orders, medication):
    dose_groups = defaultdict(list)
    for order in orders:
        dose = order['dose']
        dose_groups[dose].append(order)
    formatted_parts = []
    for dose, vial_list in dose_groups.items():
        vial_count = len(vial_list)
        units = vial_list[0]['units']
        concentration = vial_list[0]['concentration']
        vial_size = vial_list[0]['vial_size']
        quantity = int(vial_list[0]['quantity'])
        if quantity > 1:
            formatted_parts.append(f"{vial_count} order(s) of {medication} <b>{dose} mg</b>. Each order includes: {medication} ({concentration} mg/mL, <b>{quantity} vials of {vial_size} mL</b>)")
        else:
            formatted_parts.append(f"{vial_count} order(s) of {medication} <b>{dose} mg</b>. Each order includes: {medication} ({concentration} mg/mL, <b>{vial_size} mL</b>)")
    return ', '.join(formatted_parts[:-1]) + ' and ' + formatted_parts[-1] if len(formatted_parts) > 1 else formatted_parts[0]


def get_rows_from_sheet():
    spreadsheet = client.open("January cleanup")
    worksheet = spreadsheet.get_worksheet(0)
    headers = worksheet.row_values(1)
    headers = list(filter(None, headers))
    return worksheet.get_all_records(expected_headers=headers)

count = 0
processed_emails = set()
for row in order_dict:
    if row.get('paid') == 'YES' and (row.get('Okay to send?') == "YES") and not row.get('Order Date'):
        email = row.get('Email Address').strip().lower()
        if email in processed_emails:
            print(f"Skipping duplicate email --> {email}")
            continue 
        print("Creating order ...")
        medication = row.get('medication')
        plan_name = row.get('duration')
        print(email, medication, plan_name)
        client_record = ClientRecord.query.filter_by(email=email).first()
        if client_record:
            # result = generate_manual_orders(medication, plan_name, client_record)
            count += 1
            processed_emails.add(email)
            # print(result)
            # time.sleep(10)
        else:
            print(f"ClientRecord not found for email --> {email}")
            processed_emails.add(email)
        print('-'*100)
    else:
        print(row)


def generate_manual_orders(medication, plan_name, client_record):
    try:
        if medication.capitalize() == "Tirzepatide":
            initial_dose = 15
        elif medication.capitalize() == "Semaglutide":
            initial_dose = 2.4
        initial_dose = float(initial_dose)
        order_date = datetime.utcnow()
        initial_dose = float(initial_dose)
        plan_duration = PLAN_MAP.get(plan_name)
        pharmacy = get_pharmacy_by_state(client_record)
        orders = prepare_manual_orders_dict(medication, plan_duration, pharmacy)
        main_order = Order(
            client_record_id=client_record.id,
            order_date=order_date,
            vial_size=orders[0].get("vial_size", None),
            initial_dose=float(orders[0].get("dose")),
            tracking_number=None,
            status="Pending",
            pharmacy=pharmacy,
            shipping_carrier=None,
            medication=medication,
            units=orders[0].get("units"),
            order_source="System Generated - DSC"
        )
        db.session.add(main_order)
        db.session.commit()
        for item in orders[1:]:
            child_order = Order(
                client_record_id=client_record.id,
                order_date=order_date,
                vial_size=item.get("vial_size", None),
                initial_dose=float(item.get("dose")),
                tracking_number=None,
                status="Pending",
                pharmacy=pharmacy,
                shipping_carrier=None,
                medication=medication,
                units=item.get("units"),
                order_source="System Generated - DSC",
                parent_order_id=main_order.id
            )
            db.session.add(child_order)
            if main_order.reference_order_ids is None:
                main_order.reference_order_ids = []
            main_order.reference_order_ids.append(child_order.id)
            main_order.goals = "Maintenance"
            db.session.commit()
        add_order_in_pharmacy_sheet(main_order, orders, 'DSC Order')
        if pharmacy:
            add_order_notes_main(main_order, orders, plan_duration)

        return main_order, orders
    except IntegrityError as e:
        db.session.rollback()
        print("Cannot create order --> " + str(e.orig))
        return False, []
    except Exception as e:
        print(f"Error creating order --> {pb_invoice_id}")
        return False, []

def add_order_notes_main(main_order, orders, plan_duration):
    goals = "Maintenance"
    medication = main_order.medication
    order_date = main_order.order_date
    vial_size = main_order.vial_size
    initial_dose = main_order.initial_dose
    units = main_order.units
    client_record_id = main_order.client_record_id
    pharmacy = main_order.pharmacy
    if pharmacy == 'Hallandale':
        DOSES_DICT = HALLANDALE_DOSES_DICT
    elif pharmacy == 'Boothwyn':
        DOSES_DICT = BOOTHWYN_DOSES_DICT
    else:
        DOSES_DICT = NO_PHARMACY
    if initial_dose.is_integer():
         initial_dose = int(initial_dose)
    quantity = DOSES_DICT.get(medication, {}).get(str(initial_dose), {}).get('quantity', None)
    if int(quantity) > 1:
        vial_size = f"{quantity} vials of {vial_size}"
    replacements = {
        'order_date': order_date.strftime("%Y-%m-%d"),
        'medication': medication,
        'vial_size': vial_size,
        'initial_dose': initial_dose,
        'units': units,
        'pharmacy': main_order.pharmacy,
        'order_vials': vials_description(orders, medication)
    }
    if plan_duration > 1:
        template = get_session_note("67971f5229583da0bc24428e")
        html_template = template.get('content', [])[0].get('htmlContent')
        replacements['plan'] = f"{plan_duration} month {goals}"
        output = []
        if len(orders) == 2:
            number_of_ins = 2
        else:
            number_of_ins = 3
        for i in range(number_of_ins):
            vial = orders[i]
            month = i + 1
            vial_size = vial['vial_size']
            units = vial['units']
            month_str = f"""<p><strong>Month {month}:</strong></p><p>Use the vial marked as <strong>{vial_size} ml</strong></p><p>Administer <strong>{units}</strong> units once weekly (every 7 days).</p><br>"""
            output.append(month_str)
        replacements['monthy_instructions'] = ''.join(output)
    # else:
    #     template = get_session_note("672b247bc12ad393e40ce33d")
    #     html_template = template.get('content', [])[0].get('htmlContent')
    #     replacements['plan'] = 'Month to months'
    for key, value in replacements.items():
        html_template = html_template.replace(f'{{{key}}}', str(value))
    consultant_id = template.get('consultant', '').get('id', None)
    content = template.get('content', [])[0]
    content['htmlContent'] = html_template
    status, note_id = create_order_note(consultant_id, [content], client_record_id, template)
    if status and note_id:
        main_order.order_note_id = note_id
        db.session.commit()

def prepare_manual_orders_dict(medication, plan_duration, pharmacy):
    if medication.capitalize() == "Tirzepatide":
        initial_dose = 15
    elif medication.capitalize() == "Semaglutide":
        initial_dose = 2.4
    plan_duration = int(plan_duration)
    doses_dict = {
        "Hallandale": HALLANDALE_DOSES_DICT,
        "Boothwyn": BOOTHWYN_DOSES_DICT
    }.get(pharmacy, NO_PHARMACY)
    medication_doses = sorted(((float(dose), details) for dose, details in doses_dict.get(medication, {}).items()))
    filtered_doses = [ (dose, details) for dose, details in medication_doses if dose >= initial_dose ]
    if not filtered_doses:
        filtered_doses = [(min(medication_doses)[0], min(medication_doses)[1])]
    dose, details = filtered_doses[0]
    dose = int(dose) if dose.is_integer() else dose
    return [
        {
            "dose": dose,
            "units": details.get("units"),
            "vial_size": details.get("vial_size"),
            "concentration": details.get("concentration"),
            "quantity": details.get("quantity"),
        }
        for _ in range(plan_duration)
    ]

def generate_invoice_summary(medication, orders):
    dose_groups = defaultdict(list)
    for order in orders:
        dose = order['dose']
        dose_groups[dose].append(order)
        vial_descriptions = []
    for dose, vial_list in dose_groups.items():
        vial_count = len(vial_list)
        units = vial_list[0]['units']
        concentration = vial_list[0]['concentration']
        vial_size = vial_list[0]['vial_size']
        quantity = int(vial_list[0]['quantity'])
        if quantity > 1:
            vial_description = f"{vial_count} order(s) of {medication} {dose} mg. Each order includes: {medication} ({concentration} mg/mL, {quantity} vials of {vial_size} mL)"
        else:
            vial_description = f"{vial_count} order(s) of {medication} {dose} mg. Each order includes: {medication} ({concentration} mg/mL, {vial_size} mL)"
        vial_descriptions.append(vial_description)
    if len(vial_descriptions) > 1:
        return ", ".join(vial_descriptions[:-1]) + " and " + vial_descriptions[-1], "vials"
    return vial_descriptions[0], "vial"

def generate_email_invoice_summary(medication, orders):
    dose_summary = {}
    for order in orders:
        dose = order.get("dose")
        if dose in dose_summary:
            dose_summary[dose]["orders"] += 1
        else:
            dose_summary[dose] = {
                "orders": 1,
                "vial_size": order.get("vial_size"),
                "concentration": order.get("concentration"),
            }
    order_texts = [f"{data['orders']} order(s) of {medication}  {dose} mg. " for dose, data in dose_summary.items()]
    if len(order_texts) > 1:
        return ", ".join(order_texts[:-1]) + " and " + order_texts[-1]
    else:
        return order_texts[0]

def create_invoice_email(email, medication, plan_duration, amount):
    try:
        client_record = ClientRecord.query.filter_by(email=email).first()
        plan_duration = PLAN_MAP.get(plan_duration)
        if client_record:
            client_record_id = client_record.id
            pharmacy = get_pharmacy_by_state(client_record)

            if not pharmacy:
                state = client_record.profile.get('address', {}).get('region', '')
                return f"The invoice could not be created because there is no pharmacy available to deliver to the state --> {state}"

            consultant_id = "6511b1ce02241ba5e276ba40" # Customer Services
            start_date = datetime.utcnow()
            date_str = datetime.now().strftime("%Y%m%d")
            formatted_time = start_date.strftime('%Y-%m-%dT%H:%M:%S.%fZ')
            invoice_number = f"DSC-{client_record.first_name.upper()}{client_record.last_name.upper()}-{date_str}-{1:02d}"

            profile = client_record.profile if client_record else {}
            region = profile["address"]["region"] if "address" in profile else ""

            email_amount = int(amount)
            amount = int(amount) * 100
            discount_data, data, total_amount = {}, {}, email_amount
            orders = prepare_manual_orders_dict(medication, plan_duration, pharmacy)
            summary, vials = generate_invoice_summary(medication, orders)
            payload = {
            "currency": "usd",
            "publishStatus": "published",
            "invoiceDate": formatted_time,
            "invoiceNumber": invoice_number,
            "billedTo": f"{client_record.first_name} {client_record.last_name}",
            "entityLinks": [
                {
                "type": "clientrecord",
                "id": get_client_id_as_per_env(client_record.id)
                }
            ],
            "lineItems": [
                {
                "editMode": False,
                "quantity": 1,
                "amount": {
                    "amount": amount,
                    "currency": "usd"
                },
                "subTotalBeforeDiscount": {
                    "amount": amount,
                    "currency": "usd"
                },
                "subTotal": {
                    "amount": amount,
                    "currency": "usd"
                },
                "description": f"{medication}",
                "product": None
                }
            ],
            "managedBillingSettings": {
                "billingMode": "unmanaged"
            },
            "description": summary,
            "companyHeader": "Dr Michel Choueiri\nZappy Health",
            "paymentOptions": {
                "enabled": True,
                "fullPaymentRequired": True,
                "depositType": "percent",
                "storeBillingInformation": True
            },
            "isEditing": False,
            "pristine": False,
            "hasLineItemTaxes": False,
            "lineItemTaxMap": {},
            "lineItemTotalTaxes": {
                "amount": 0,
                "currency": "usd"
            },
            "subTotal": {
                "amount": amount,
                "currency": "usd"
            },
            "taxPercent": 0,
            "tax": {
                "amount": 0,
                "currency": "usd"
            },
            "total": {
                "amount": amount,
                "currency": "usd"
            },
            "amountDue": {
                "amount": amount,
                "currency": "usd"
            },
            "asConsultantId": '64421e701e1676acd798901c' #michel@covidchecktoday.com
            }
            conn, headers = headers_and_connection_for_platform()
            conn.request("POST", "/api/consultant/payments/invoices", json.dumps(payload), headers)
            res = conn.getresponse()
            if res.code == 200:
                print(f"Invoice created sucessfully")
                invoice_data = json.loads(res.read().decode("utf-8"))
                new_invoice_id = invoice_data.get('id')
                pb_invoice = PbInvoice(
                    pb_invoice_id=new_invoice_id,
                    client_record_id=client_record_id,
                    status=invoice_data.get('paymentStatus'),
                    form_request_id=None,
                    date_created=datetime.utcnow(),
                    date_modified=datetime.utcnow(),
                    pb_invoice_metadata=invoice_data
                )
                db.session.add(pb_invoice)
                db.session.commit()
                print("Created new PbInvoice record.")
                send_invoice(new_invoice_id)
                try:
                    email_invoice_summary = generate_email_invoice_summary(medication, orders)
                    email_placeholders = {
                        "first_name": client_record.first_name,
                        "medication_name": medication,
                        "plan_duration": plan_duration,
                        "order_details": email_invoice_summary,
                        "invoice_date": datetime.utcnow().strftime('%d %b, %Y'),
                        "total_amount": total_amount,
                        "invoice_number": invoice_data.get('invoiceNumber', 'N/A'),
                        "payment_link": f"https://my.practicebetter.io/#/u/invoices/{new_invoice_id}/pay",
                        "discount_code": "",
                        "discount_amount": "",
                        "discounted_amount": email_amount,
                        "session_note_link": ""
                    }
                    print(email_placeholders)
                    send_invoice_email.apply_async(args=[client_record.id, client_record.email, email_placeholders])
                    pass
                except Exception as e:
                    print(f"Error in sending invoice email: {e}")
            else:
                print("Might be some issue with invoice creating api please check")
                return None
        else:
            print("------------------------------Not Found for this email------------------------------")
    except Exception as e:
        print(f"Error creating invoice --> {e}")