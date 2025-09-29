import json
import os
import re
import csv
import gspread
from datetime import datetime
from oauth2client.service_account import ServiceAccountCredentials
from dotenv import load_dotenv
from sqlalchemy import func, and_
from app.models import Order, ClientRecord, PbPackage
from app.database import db
from app.helpers.time_zone_helper import parse_order_datetime
from config import settings, Config
from app.services.sengrid_service import send_email
from app.services.practice_better_service import create_one_time_client_package, create_one_time_payment_plan, get_pb_client_payment_plans
import time
from app.services import *
load_dotenv()
COUNTRY_CODE=os.getenv("COUNTRY_CODE")
ORDER_SHEET_NAME=os.getenv("ORDER_SHEET_NAME")
KNOWLEDGE_SHEET_NAME=os.getenv("KNOWLEDGE_SHEET_NAME")
GOOGLE_SERVICE_ACCOUNT_JSON=os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
GOOGLE_SERVICE_ACCOUNT_JSON=json.loads(GOOGLE_SERVICE_ACCOUNT_JSON)

scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_dict(GOOGLE_SERVICE_ACCOUNT_JSON, scope)
client = gspread.authorize(creds)

def get_tags(tag_ids):
    tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    return [tag.to_dict()['name'] for tag in tags]

def send_emails():
    spreadsheet = client.open("Unpaid invoices")
    worksheet = spreadsheet.get_worksheet(0)
    headers = worksheet.row_values(1)
    headers = list(filter(None, headers))
    invoices = worksheet.get_all_records(expected_headers=headers)
    no_session_client=[]
    cancelled_account = 0
    cases = []
    count_2 = 0
    no_vf = 0
    count = 0
    no_form = 0
    no_session_id = 0
    vf_session_note = 0
    count_1 = 0
    vf_count = 0
    ic_count = 0
    no_package = 0
    paid_count = 0
    has_form_count = 0
    for index, invoice in enumerate(invoices):  
        print(index)
        email = invoice.get('Email').strip()
        client_record = ClientRecord.query.filter_by(email=email).first()
        if client_record:
            names = get_tags(client_record.related_tags)
        else:
            names = []
        if client_record and "Sts_cancelled" in names:
            cancelled_account = cancelled_account + 1
            print(f"Sts_cancelled account -- {client_record.first_name}")
        elif email and client_record:
            latest_invoice = (
                PbInvoice.query
                .filter(PbInvoice.client_record_id == client_record.id)  # Filter by client_record_id
                .order_by(PbInvoice.created_at.desc())  # Order by latest created_at
                .first()  # Get the latest invoice
            )
            if latest_invoice and latest_invoice.status == "paid":
                paid_count = paid_count + 1
                print("Paid Invoice")
            elif latest_invoice:
                new_amount = latest_invoice.pb_invoice_metadata.get('total', {}).get('amount', 0) or 0
                invoice_number = latest_invoice.pb_invoice_metadata.get("invoiceNumber")
                amount = int(re.sub(r"[^\d]", "", invoice.get('Invoice')))
                print(email)
                print(int(new_amount/100), int(amount/100))
                # if not (int(new_amount/100) == int(amount/100)):
                #     print("Amount not matched")
                #     cases.append(invoice)
                #     count_1 = count_1 + 1
                #     count_2 = count_2 + 1
                # else:
                medication = ""
                payment_link = f"https://my.practicebetter.io/#/u/invoices/{latest_invoice.pb_invoice_id}/pay"
                count = count + 1
                if latest_invoice.form_request_id:
                    ic_count = ic_count + 1
                    form_request = latest_invoice.form_request
                    if form_request.package:
                        duration = form_request.package.plan
                    else:
                        duration = "3 month"
                    medication = form_request.medication
                    if not form_request.session_note_id:
                        no_session_client.append({"clientrecord": client_record.id, "form": form_request.id})
                        no_session_id = no_session_id + 1
                    note_link = f"https://my.practicebetter.io/#/u/notes/{form_request.session_note_id}/view"
                    has_form_count = has_form_count + 1
                    print(f"IC inovice amount -- {new_amount, duration, medication, note_link}")
                else:
                    latest_follow_up = (
                        VirtualFollowUp.query
                        .filter(VirtualFollowUp.client_record_id == client_record.id)
                        .filter(VirtualFollowUp.completed == True)
                        .order_by(VirtualFollowUp.completed_at.desc())
                        .first()
                    )
                    if latest_follow_up:
                        if latest_follow_up.new_medication:
                            print(f"New Medication --> {latest_follow_up.new_medication}")
                            medication = latest_follow_up.new_medication.capitalize()
                        elif latest_follow_up.medication:
                            print(f"Medication --> {latest_follow_up.medication}")
                            medication = latest_follow_up.medication.capitalize()
                        else:
                            medication = ""
                    else:
                        no_form = no_form + 1
                        medication = ""
                    if latest_follow_up and latest_follow_up.session_note_id:
                        vf_session_note = vf_session_note + 1
                        note_link = f"https://my.practicebetter.io/#/u/notes/{latest_follow_up.session_note_id}/view"
                    else:
                        no_vf = no_vf + 1
                        note_link = "https://my.practicebetter.io/#/u/notes/list"
                    vf_count = vf_count + 1
                    duration = "Month to month"
                    print(f"VF inovice amount -- {new_amount}")
                email_placeholders = {
                    "first_name": client_record.first_name,
                    "payment_link": payment_link,
                    "plan_duration": duration,
                    "plan_duration1": duration.lower(),
                    "session_note_link": note_link,
                    "medication": medication,
                    "total_amount": new_amount/100,
                    "invoice_number": invoice_number
                }
                # send_email(email, "d-85b556253ed64fbba3be92ab7e842350", email_placeholders)
                print(email_placeholders)
            else:
                cases.append(invoice)
                count_1 = count_1 + 1
                print("No Invoice found")
        else:
            cases.append(invoice)
            count_1 = count_1 + 1
        print("-"*100)