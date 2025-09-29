
for email in emails:
    cell = worksheet.find(email)
    client_record = ClientRecord.query.filter_by(email=email.strip().lower()).first()
    gender = client_record.profile.get('genderIdentity')[0].lower() if client_record.profile.get('genderIdentity', None) else ''
    if cell:
        print(email)
        print(email)
        print("-" * 100)
        worksheet.update_cell(cell.row, header_column_index, gender)
    else:
        print("Cell not found")


start_date = datetime(2024, 12, 14)
end_date = datetime(2024, 12, 29, 23, 59, 59)
orders = Order.query.filter(
    and_(
        Order.order_date >= start_date,
        Order.order_date <= end_date,
        Order.parent_order_id.is_(None)
    )
).all()

spreadsheet = client.open(ORDER_SHEET_NAME)
worksheet = spreadsheet.get_worksheet(0)
headers = worksheet.row_values(1)
headers = list(filter(None, headers))
orders = worksheet.get_all_records(expected_headers=headers)
aa = []
for order_data in orders:
    aa.append(order_data.get('FEDEX STATUS').strip())




from app.helpers.manual_order_helper import *
generate_manual_orders
medication = "Tirzepatide"
initial_dose = 10
plan_name = "6 month"
goals = "Escalation"
client_record = ClientRecord.query.get("6662b77639380a84857ab759")


from datetime import datetime, timedelta
from sqlalchemy import func

# Calculate date 10 days ago
ten_days_ago = datetime.now().date() - timedelta(days=20)

sessions = (
    PbSession.query
    .join(PbSession.pb_invoice)
    .join(PbSession.virtual_follow_up)
    .join(PbSession.client_record)
    .filter(
        PbSession.pb_invoice.has(PbInvoice.status == 'paid'),
        PbSession.virtual_follow_up.has(VirtualFollowUp.status == 'Reviewed'),
        PbSession.virtual_follow_up.has(VirtualFollowUp.order_date != None),
        PbSession.virtual_follow_up.has(VirtualFollowUp.order_placed == False),
        PbSession.virtual_follow_up.has(
            func.date(VirtualFollowUp.order_date) >= ten_days_ago
        )  # Check if order_date is within the last 10 days
    )
    .all()
)

sessions = (
    PbSession.query
    .join(PbSession.pb_invoice)
    .join(PbSession.virtual_follow_up)
    .with_entities(VirtualFollowUp.order_date)  # Retrieve only order_date
    .filter(
        PbSession.pb_invoice.has(PbInvoice.status == 'paid'),
        PbSession.virtual_follow_up.has(VirtualFollowUp.status == 'Reviewed'),
        PbSession.virtual_follow_up.has(VirtualFollowUp.order_date != None),
        PbSession.virtual_follow_up.has(VirtualFollowUp.order_placed == False),
    )
    .all()
)

for session in sessions:
    print(session.virtual_follow_up.order_date)




import csv
from sqlalchemy.sql import func, cast
from sqlalchemy import DateTime, Integer
from datetime import datetime
import csv
from datetime import datetime
csv_file_path = 'not_in_sheet_orders.csv'
from app.workers.jobs.practice_better_job import get_paid_invoice_date_amount


december_start = datetime(2024, 12, 1)
december_end = datetime(2024, 12, 30, 23, 59, 59)

paid_invoice_counts = (
    db.session.query(
        PbInvoice.client_record_id,
        func.count(PbInvoice.id).label('invoice_count'),
        func.array_agg(PbInvoice.pb_invoice_id).label('invoice_ids')  # Collecting invoice IDs in an array
    )
    .filter(
        PbInvoice.status == 'paid',
        cast(
            PbInvoice.pb_invoice_metadata['paymentHistory'][0]['paymentDate'].astext, DateTime
        ).between(december_start, december_end)
    )
    .group_by(PbInvoice.client_record_id)
    .having(func.count(PbInvoice.id) > 0)
    .all()
)
 

def get_refund_date(payment_history):
    for payment in payment_history:
        if payment.get('refunded') and 'refunds' in payment:
            latest_refund = payment['refunds'][-1]
            refund_date_str = latest_refund.get('dateCreated')
            if refund_date_str:
                return refund_date_str
    return None

with open(csv_file_path, mode='w', newline='', encoding='utf-8') as file:
    writer = csv.writer(file)
    writer.writerow([
        "Client Name", "Client Email", "Client ID", "PB Link", "Invoice Date Created", "Invoice Payment Date", 
        "Invoice Amount", "State", "Last Order Date", "Last Refund Date", "Number of Paid Invoices", "PB Invoice Ids"
    ])
    for invoice in paid_invoice_counts:
        client_record_id = invoice[0]
        paid_invoices_count = invoice[1]
        pb_invoice_ids = invoice[2]
        client = ClientRecord.query.get(client_record_id)
        client_name = f"{client.first_name} {client.last_name}"
        client_email = client.email
        pb_link = f"https://my.practicebetter.io/#/p/clients/{client_record_id}"
        last_order = (
            Order.query.filter(Order.client_record_id == client_record_id)
            .order_by(Order.order_date.desc())
            .first()
        )
        order_date = last_order.order_date if last_order else "N/A"
        latest_invoice = (
            PbInvoice.query
            .filter(PbInvoice.pb_invoice_id.in_(pb_invoice_ids))  # Filter invoices by pb_invoice_ids
            .order_by(
                cast(
                    PbInvoice.pb_invoice_metadata['paymentHistory'][0]['paymentDate'].astext, DateTime
                ).desc()
            )
            .first()  # Get the latest invoice
        )
        date, amount = get_paid_invoice_date_amount(latest_invoice.pb_invoice_metadata)
        writer.writerow([
            client_name, 
            client_email, 
            client_record_id,
            pb_link,
            latest_invoice.date_created,
            date,
            amount,
            client.profile.get('address', {}).get('region', 'N/A'),
            order_date,
            get_refund_date(latest_invoice.pb_invoice_metadata.get('paymentHistory', [])),
            paid_invoices_count, 
            pb_invoice_ids
        ])

print(f"CSV report has been successfully created: {csv_file_path}")

    





latest_invoice = (
    PbInvoice.query
    .filter(PbInvoice.id.in_(pb_invoice_ids))  # Filter invoices by pb_invoice_ids
    .order_by(
        cast(
            PbInvoice.pb_invoice_metadata['paymentHistory'][0]['paymentDate'].astext, DateTime
        ).desc()
    )
    .first()  # Get the latest invoice
)



from sqlalchemy.sql.expression import cast
from sqlalchemy.types import DateTime
from datetime import datetime
december_start = datetime(2024, 12, 1)
december_end = datetime(2024, 12, 31, 23, 59, 59)

paid_invoices = (
    PbInvoice.query
    .filter(
        PbInvoice.status == 'paid',
        cast(
            PbInvoice.pb_invoice_metadata['paymentHistory'][0]['paymentDate'].astext, DateTime
        ).between(december_start, december_end)
    )
    .order_by(
        cast(
            PbInvoice.pb_invoice_metadata['paymentHistory'][0]['paymentDate'].astext, DateTime
        ).asc()
    )
    .all()
)


paid_invoice_counts = (
    PbInvoice.query(
        PbInvoice.client_record_id,
        func.count(PbInvoice.id).label('invoice_count')
    )
    .filter(
        PbInvoice.status == 'paid',
        cast(
            PbInvoice.pb_invoice_metadata['paymentHistory'][0]['paymentDate'].astext, DateTime
        ).between(december_start, december_end)
    )
    .group_by(PbInvoice.client_record_id)
    .having(func.count(PbInvoice.id) > 1)  # Only clients with more than 1 invoice
    .all()
)


from datetime import datetime
from sqlalchemy import desc
from app.helpers.order_helper import *
from app.services import *


start_date = datetime(2024, 12, 14)
end_date = datetime(2024, 12, 19)
for email_dict in emails:
    email = email_dict.get('email')
    print(f"Processing email: {email}")
    client_record = ClientRecord.query.filter_by(email=email).first()
    if client_record:
        parent_order = (
            Order.query
            .filter_by(client_record_id=client_record.id, parent_order_id=None)
            .filter(Order.order_date.between(start_date, end_date))
            .order_by(desc(Order.order_date))
            .first()
        )
        if parent_order:
            form_request = FormRequest.query.filter_by(client_record_id=client_record.id, status="Reviewed").first()
            if form_request:
                package = form_request.package
                plan_duration = PLAN_MAP[package.plan]
                orders = prepare_orders_dict(form_request, plan_duration)
                add_order_notes_once(parent_order, orders, plan_duration, form_request)
            else:
                print('FormRequest not found for notes.')
            # print(f"Most recent parent order for {email}: {parent_order.id}")
        else:
            print(f"No parent orders found for {email} within the date range.")
    else:
        print(f"Client not found for email: {email}. Continuing...")
        continue



for task in tasks:
    client_record = task.client_record
    name = f"{client_record.first_name} {client_record.last_name}"
    email = client_record.email
    pb_link = f"https://my.practicebetter.io/#/p/clients/{client_record.id}"
    status = task.completed
    title = task.title
    notes = task.notes
    message = task.message
    consultant = f"{task.user.first_name} {task.user.last_name}"

csv_file_path = "nov-tasks.csv"

with open(csv_file_path, mode='w', newline='', encoding='utf-8') as file:
    writer = csv.writer(file)
    writer.writerow([
        "Client Name", "Client Email", "Client ID", "PB Link", "Task Created At"
        "Task Status", "Task Title", "Task Notes", "Task Message", "Consultant"
    ])
    for task in tasks:
        client_record = task.client_record
        name = f"{client_record.first_name} {client_record.last_name}"
        email = client_record.email
        pb_link = f"https://my.practicebetter.io/#/p/clients/{client_record.id}"
        status = "Completed" if task.completed else "Pending"
        title = task.title or ""
        notes = task.notes or ""
        message = task.message or ""
        consultant = f"{task.user.first_name} {task.user.last_name}"
        writer.writerow([name, email, client_record.id, pb_link, task.date_created, status, title, notes, message, consultant])





sessions = (
    PbSession.query
    .join(PbSession.virtual_follow_up)
    .join(PbSession.client_record)
    .filter(
        PbSession.virtual_follow_up.has(VirtualFollowUp.status == 'Reviewed'),
        PbSession.session_date == 

    )
    .all()
)

for session in sessions:
    print(f"Session --> {session.id}")
    form_request = session.virtual_follow_up
    note_id = form_request.session_note_id
    client_record_id = session.client_record_id
    template = get_session_note("672d8037360fa7723652921f")
    consultant_id = template.get('consultant', '').get('id', None)
    content = replace_placeholders(template, None, form_request)
    status, note_id = update_order_note_fine(consultant_id, content, client_record_id, template, note_id)
    if status:
        print(f"Updated --> {client_record_id}")

def add_order_notes_once(main_order, orders, plan_duration, form_request):
    medication = main_order.medication
    order_date = main_order.order_date
    initial_dose = main_order.initial_dose
    vial_size = orders[0].get('vial_size')
    units = orders[0].get('units')
    note_id = form_request.order_note_id
    client_record_id = main_order.client_record_id
    replacements = {
        'order_date': order_date.strftime("%Y-%m-%d"),
        'medication': medication,
        'vial_size': vial_size,
        'initial_dose': initial_dose,
        'units': units
    }
    if plan_duration > 1:
        template = get_session_note("672b24d3c12ad393e40ce443")
        html_template = template.get('content', [])[0].get('htmlContent')
        replacements['plan'] = f"{plan_duration} month {form_request.goals}"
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
                formatted_parts.append(f"{vial_count} order(s) of {form_request.medication} <b>{dose} mg</b>. Each order includes: {form_request.medication} ({concentration} mg/mL, <b>{quantity} vials of {vial_size} mL</b>)")
            else:
                formatted_parts.append(f"{vial_count} order(s) of {form_request.medication} <b>{dose} mg</b>. Each order includes: {form_request.medication} ({concentration} mg/mL, <b>{vial_size} mL</b>)")
        replacements['order_vials'] = ', '.join(formatted_parts[:-1]) + ' and ' + formatted_parts[-1] if len(formatted_parts) > 1 else formatted_parts[0]
        output = []
        for i in range(3):
            vial = orders[i]
            month = i + 1
            vial_size = vial['vial_size']
            units = vial['units']
            month_str = f"""<p><strong>Month {month}:</strong></p><p>Use the vial marked as <strong>{vial_size} ml</strong></p><p>Administer <strong>{units}</strong> units once weekly (every 7 days).</p><br>"""
            output.append(month_str)
        replacements['monthy_instructions'] = ''.join(output)
    else:
        template = get_session_note("672b247bc12ad393e40ce33d")
        html_template = template.get('content', [])[0].get('htmlContent')
        replacements['plan'] = 'Month to months'
    for key, value in replacements.items():
        html_template = html_template.replace(f'{{{key}}}', str(value))
    consultant_id = template.get('consultant', '').get('id', None)
    content = template.get('content', [])[0]
    content['htmlContent'] = html_template
    status, note_id = update_order_note(consultant_id, [content], client_record_id, template, note_id)
    print(status)


import csv
import os


csv_file_path = os.path.join(os.getcwd(), "final_orders.csv")
emails = []
try:
    with open(csv_file_path, mode='r', newline='', encoding='utf-8') as csv_file:
        csv_reader = csv.DictReader(csv_file)
        for row in csv_reader:
            email = row.get('EMAIL ADDRESS')
            emails.append(email)
except FileNotFoundError:
    print(f"CSV file not found at: {csv_file_path}")
except Exception as e:
    print(f"An error occurred: {e}")

for order in parent_orders:
    if order.client_record and order.client_record.email:  # Ensure client_record and email exist
        if order.client_record.email in emails:
            present_count += 1
        else:
            not_present_count += 1
    else:
        not_present_count += 1  # Count orders without a valid email as not present

from datetime import datetime
from sqlalchemy import or_, and_

# Define the date range
start_date = datetime(2024, 12, 14)
end_date = datetime.utcnow()

# Query to fetch only parent orders
parent_orders = (
    db.session.query(Order)
    .filter(
        or_(Order.tracking_number == None, Order.tracking_number == ""),  # Check NULL or empty string
        and_(Order.order_date >= start_date, Order.order_date <= end_date),  # Date range
        Order.parent_order_id == None  # Only parent orders
    )
    .order_by(Order.order_date.desc())  # Optional: Order by order_date descending
    .all()
)

# Print or process the results
for order in parent_orders:
    print(order)









import csv
from sqlalchemy.sql import func, cast
from sqlalchemy import DateTime, Integer, and_, extract
from datetime import datetime
csv_file_path = 'completed_forms_dec_new.csv'
from app.workers.jobs.practice_better_job import get_paid_invoice_date_amount

december_start = datetime(2024, 12, 1)
december_end = datetime(2024, 12, 30, 23, 59, 59)

subquery = db.session.query(
    VirtualFollowUp.client_record_id,
    func.max(VirtualFollowUp.completed_at).label('latest_completed_at')
).filter(
    and_(
        extract('year', VirtualFollowUp.completed_at) == 2024,
        extract('month', VirtualFollowUp.completed_at) == 12,
        VirtualFollowUp.completed == True
    )
).group_by(VirtualFollowUp.client_record_id).subquery()

completed_followups = VirtualFollowUp.query.join(
    subquery,
    and_(
        VirtualFollowUp.client_record_id == subquery.c.client_record_id,
        VirtualFollowUp.completed_at == subquery.c.latest_completed_at
    )
).all()


def get_refund_date(payment_history):
    for payment in payment_history:
        if payment.get('refunded') and 'refunds' in payment:
            latest_refund = payment['refunds'][-1]
            refund_date_str = latest_refund.get('dateCreated')
            if refund_date_str:
                return refund_date_str
    return None

with open(csv_file_path, mode='w', newline='', encoding='utf-8') as file:
    writer = csv.writer(file)
    writer.writerow([
        "Client Name", "Client Email", "Client ID", "PB Link", "Pb Form Link", "Form Completed At", "Form Status", "Schedule Order Date","Consultant","Latest Invoice Date Created", "Latest Invoice Payment Date", 
        "Invoice Amount", "State", "Last Order Date", "Last Refund Date", "Number of Paid Invoices", "PB Invoice Ids"
    ])
    for form in completed_followups:
        client_record_id = form.client_record_id
        completed_at = form.completed_at.strftime("%m/%d/%Y")
        status = form.status
        pb_form_link = f"https://my.practicebetter.io/#/p/clients/{client_record_id}/forms/{form.form_request_id}"
        user = User.query.get(form.user_id)
        consultant = f"{user.first_name} {user.last_name}"
        paid_invoices = (
            PbInvoice.query.filter(
                PbInvoice.client_record_id == client_record_id,
                PbInvoice.status == 'paid',
                # cast(
                #     PbInvoice.pb_invoice_metadata['paymentHistory'][0]['paymentDate'].astext, DateTime
                # ).between(december_start, december_end)
            )
            .all()
        )
        paid_invoices_count = len(paid_invoices)
        pb_invoice_ids = [paid_invoice.pb_invoice_id for paid_invoice in paid_invoices]
        client = ClientRecord.query.get(client_record_id)
        client_name = f"{client.first_name} {client.last_name}"
        client_email = client.email
        pb_link = f"https://my.practicebetter.io/#/p/clients/{client_record_id}"
        last_order = (
            Order.query.filter(Order.client_record_id == client_record_id)
            .order_by(Order.order_date.desc())
            .first()
        )
        order_date = last_order.order_date.strftime("%m/%d/%Y") if last_order else "N/A"
        latest_invoice = (
            PbInvoice.query
            .filter(PbInvoice.pb_invoice_id.in_(pb_invoice_ids))
            .order_by(
                cast(
                    PbInvoice.pb_invoice_metadata['paymentHistory'][0]['paymentDate'].astext, DateTime
                ).desc()
            )
            .first()
        )
        if latest_invoice:
            date, amount = get_paid_invoice_date_amount(latest_invoice.pb_invoice_metadata)
        else:
            date = "N/A"
            amount = "N/A"
        writer.writerow([
            client_name, 
            client_email, 
            client_record_id,
            pb_link,
            pb_form_link,
            completed_at,
            status,
            form.order_date.strftime("%m/%d/%Y") if form.order_date else 'N/A',
            consultant,
            latest_invoice.date_created.strftime("%m/%d/%Y") if latest_invoice else 'N/A',
            date,
            amount,
            client.profile.get('address', {}).get('region', 'N/A'),
            order_date,
            get_refund_date(latest_invoice.pb_invoice_metadata.get('paymentHistory', [])) if latest_invoice else 'N/A', 
            paid_invoices_count, 
            pb_invoice_ids
        ])
