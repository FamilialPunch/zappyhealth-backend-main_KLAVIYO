import os
import http.client
import json

from sqlalchemy import values
from sympy import im
from config import settings, Config
from dotenv import load_dotenv
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from app.models import (
    FormRequest,
    VirtualFollowUp,
    PbSession,
    PbPackage,
    PbInvoice,
    PbTask,
    PLANS_DICT,
    PbClientPackage,
    ClientRecord,
    get_pharmacy_and_dose_dict
)
from app.models.client_record import find_or_create_client_record
from app.helpers.ai_summariser_ic import (
    process_form_with_ai_ic,
    assign_pb_session_to_form_request
)
from app.helpers.ai_summariser_vf import  (
    process_form_with_ai_vf,
    assign_pb_session_to_vitual_followup
)
from app.database import db
from app.workers.email_worker import (
    send_invoice_email,
    send_renewal_request_invoice_email,
    send_manual_invoice_email
)
from app.helpers.medication_dose_helper import (
    LONGEVITY_MEDICATIONS_WITH_STACKS,
    get_note_for_peptide_med
)

IC_FORMS_IDS = [
    "6729169fd97dc2e0e3624318",
    "678ed1c9476f31444fb9b9b6",
    "67908a36ba70b4b946737d00",
    "678a087f8639ad4f5c852292",
    "678a07358639ad4f5c851fc4",
    "67901483b91d415245e2be6c",
    "67901066b91d415245e277f0",
    "67d138817568c354bc68be83",
    "67d139407568c354bc68c1b0",
    "67dde1c47928baa677c166b7", #--> Weagovy Form
    "67d4844488106d5b16fdb991", #--> Longevity Form
    "6463f6478b54b82d2bff1bae", #--> Insurance Form
    "67d135d17568c354bc68b70d", #--> Zepbound Form
    "682cc9b0296113b2f41ea42b", #--> Liraglutide Form,
    "685c7074e5286050cb4c6abf", #--> New Semaglutide Form
]

PEPTIDE_STACKS = {
    "Longevity Life Stack": ["Glutathione", "Sermorelin", "NAD+"],
    "Recovery Boost Stack": ["Glutathione", "NAD+"],
    "Deep Sleep Stack": ["Sermorelin", "NAD+"]
}

load_dotenv()
client_id = os.environ['PRACTICE_BETTER_CLIENT_ID']
client_secret = os.environ['PRACTICE_BETTER_CLIENT_SECRET']
API_ENDPOINT = os.environ['PRACTICE_BETTER_URL']
PLATFORM_ENDPOINT = os.environ['PLATFORM_ENDPOINT']

def get_client_id_as_per_env(client_record_id):
    if Config.is_production():
        return client_record_id
    else:
        return "6662b77639380a84857ab759"

def dose_adjustment(virtual_follow_up):
    print(virtual_follow_up.id)
    try:
        if virtual_follow_up.discontinue_medication:
            return "<p><strong>Note:</strong> Please discontinue your medication.</p>"
        client_record = virtual_follow_up.client_record
        state = client_record.profile.get('address', {}).get('region', None) if client_record.profile else None
        dose = virtual_follow_up.dose
        new_dose = virtual_follow_up.new_dose
        medication = virtual_follow_up.medication
        new_medication = virtual_follow_up.new_medication
        current_dose = new_dose if new_dose else dose
        combo_medication = virtual_follow_up.combo_medication
        new_dose = '15' if new_dose == '17' else new_dose

        if combo_medication and combo_medication != "No Preference":
            current_medication = combo_medication
        else:
            current_medication = new_medication if new_medication else medication

        if current_medication in LONGEVITY_MEDICATIONS_WITH_STACKS:
            if state in ["AR", "CA", "KS", "MI", "MN", "MS", "MA", "NM", "NJ", "OH", "WA", "WV"]:
                pharmacy = "AbsoluteRx"
            else:
                pharmacy = "Hallandale"

            if current_medication in PEPTIDE_STACKS:
                components = PEPTIDE_STACKS[current_medication]
                note_parts = []
                note_parts.append(f"<p><strong><u>Dosing Instructions:</u></strong></p><br>")
                note_parts.append(f"<h3><b><i>{current_medication}:</i></b></h3>")

                for med in components:
                    med_title = f"<b>{med}</b><br>"
                    med_note = get_note_for_peptide_med(med, pharmacy)
                    note_parts.append(med_title + med_note + "<hr>")
                note = "\n".join(note_parts).rstrip("<hr>")  # remove final separator if needed
            else:
                note = "<p><strong><u>Dosing Instructions:</u></strong></p><br>"
                note += f"<b>{current_medication}</b><br>" + get_note_for_peptide_med(current_medication, pharmacy, new_dose)
            return note

        else:
            note = ""
            note += "<p><strong><u>Medication Adjustment Plan:</u></strong></p><br>"

            if new_medication and medication and (medication != new_medication):
                note += f"<p><strong>• Medication:</strong> Changed to <strong>{current_medication}</strong> from <strong>{medication}</strong>.</p>"
            elif current_medication:
                note += f"<p>Your current medication: <strong>{current_medication}</strong></p><br>"
            else:
                note += "<p>No current medication specified.</p><br>"

            if dose and new_dose and (new_dose != dose):
                if float(new_dose) > float(dose):
                    note += f"<p>Your suggested dose: Increase from {dose} mg to {new_dose} mg.</p>"
                elif float(new_dose) < float(dose):
                    note += f"<p>Your suggested dose: Decrease from {dose} mg to {new_dose} mg.</p>"
                else:
                    note += f"<p>Your suggested dose: Stay at the {dose} mg.</p>"
            elif dose:
                note += f"<p>Your suggested dose: Stay at the {dose} mg.</p>"
            return note

    except Exception as e:
        print(f"An error occurred: {e}")
        return "<p>There was an issue generating your medication adjustment plan.</p>"

def new_order_note(virtual_follow_up):
    dose = virtual_follow_up.dose
    new_dose = virtual_follow_up.new_dose
    medication = virtual_follow_up.medication
    new_medication = virtual_follow_up.new_medication
    combo_medication = virtual_follow_up.combo_medication
    current_dose = new_dose if new_dose else dose

    if combo_medication and combo_medication != "No Preference":
        current_medication = combo_medication
    else:
        current_medication = new_medication if new_medication is not None else medication

    include_dose = current_medication not in LONGEVITY_MEDICATIONS_WITH_STACKS
    order_date = virtual_follow_up.order_date.strftime('%B %d, %Y') if virtual_follow_up.order_date else None
    return f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Order Note</title>
        </head>
        <body>
            <h3>Your Next Order Details:</h3>
            <p><strong>Medication:</strong> {current_medication}</p>
            {f'<p><strong>Dose:</strong> {current_dose} mg</p>' if include_dose else ''}
            <p><strong>Order Date:</strong> {order_date}</p>
            <p>We automatically assess your medication needs and place orders as required. A notification will be sent to you as soon as your order is placed.</p>
        </body>
        </html>
        """

def replace_placeholders(template, form_request=None, virtual_follow_up=None, renewal_request = None):
    if form_request:
        message = form_request.message_to_patient
        replacements = {
            'ic_hpi': f"{form_request.ic_hpi}",
            'ic_pmh': f"{form_request.ic_pmh}",
            'message_to_patient': message,
            'first_name': f"{form_request.client_record.first_name}",
        }
    elif virtual_follow_up:
        replacements = {
            'vf_interval_history': f"{virtual_follow_up.vf_interval_history}",
            'vf_weight_loss_history': f"{virtual_follow_up.vf_weight_loss_history}",
            'dose_adjustment': dose_adjustment(virtual_follow_up),
            'message_to_patient': f"{virtual_follow_up.message_to_patient}",
            'new_order_detail': new_order_note(virtual_follow_up),
        }
    elif renewal_request:
        message = renewal_request.message_to_patient
        replacements = {
            'message_to_patient': message,
            'first_name': f"{renewal_request.client_record.first_name}",
        }

    data = template.get('content', [])
    for item in data:
        if item['htmlContent'] == "<p>new_order_detail</p><p><br></p><p><em>(Please note that orders cannot be placed if there is an overdue balance.)</em></p>" and virtual_follow_up.order_date is None:
            data.remove(item)

        else:
            for placeholder, value in replacements.items():
                if placeholder in item['htmlContent']:
                    item['htmlContent'] = item['htmlContent'].replace(placeholder, value)

        # if item['id'] in add_answer_keys:  # Fix the variable name here
        #     item['answer'] = add_answer_keys[item['id']]
    return data

def update_session_note(template_id, client_record_id, form_request, virtual_follow_up, renewal_request):
    try:
        if form_request:
            note_id = form_request.session_note_id
        elif virtual_follow_up:
            note_id = virtual_follow_up.session_note_id
        elif renewal_request:
            note_id = renewal_request.session_note_id

        template = get_session_note(template_id)
        consultant_id = template.get('consultant', '').get('id', None)
        content = replace_placeholders(template, form_request, virtual_follow_up, renewal_request)
        payload = json.dumps({
          "asConsultantId": consultant_id,
          "revision": 1,
          "clientRecordId": get_client_id_as_per_env(client_record_id),
          "name": template.get('name'),
          "notify": True,
          "sessionDate": datetime.utcnow().isoformat() + 'Z',
          "datePrepared": datetime.utcnow().isoformat() + 'Z',
          "content": content,
          "sign": False,
          "autoSaved": False,
          "completionStatus": "inprogress",
          "procedureCodes": [],
          "diagnosisCodes": [],
          "procedureCodesPublishStatus": "draft",
          "diagnosisCodesPublishStatus": "draft",
          "publishStatus": "published",
          "artifacts": [],
          "protocolIds": [],
          "labRequestIds": []
        })
        conn, headers = headers_and_connection_for_platform()
        conn.request("PUT", f"/api/consultant/sessionnotes/{note_id}?autosaved=false&resolve=true", payload, headers)
        res = conn.getresponse()
        if res.code == 200:
            response = json.loads(res.read().decode("utf-8"))
            note_id = response.get('id', None)
            print(f"Session Note Upated sucessfully --> {note_id}")
            return True, note_id
        else:
            print(res.read().decode("utf-8"))
            print("Might be some issue with api please check")
            return False, None
    except Exception as e:
        print(f"Error creating note --> {e}")
        return False, None

def create_session_note(template_id, client_record_id, form_request, virtual_follow_up, renewal_request, session_id = ''):
    try:
        template = get_session_note(template_id)
        consultant_id = template.get('consultant', '').get('id', None)
        content = replace_placeholders(template, form_request, virtual_follow_up, renewal_request)
        payload = json.dumps({
          "asConsultantId": consultant_id,
          "revision": 1,
          "clientRecordId": get_client_id_as_per_env(client_record_id),
          "name": template.get('name'),
          "notify": True,
          "sessionDate": datetime.utcnow().isoformat() + 'Z',
          "datePrepared": datetime.utcnow().isoformat() + 'Z',
          "content": content,
          "sign": False,
          "autoSaved": False,
          "completionStatus": "inprogress",
          "procedureCodes": [],
          "diagnosisCodes": [],
          "procedureCodesPublishStatus": "draft",
          "diagnosisCodesPublishStatus": "draft",
          "publishStatus": "published",
          "artifacts": [],
          "bookingId": session_id,
          "protocolIds": [],
          "labRequestIds": []
        })
        conn, headers = headers_and_connection_for_platform()
        conn.request("POST", "/api/consultant/sessionnotes", payload, headers)
        res = conn.getresponse()
        if res.code == 200:
            response = json.loads(res.read().decode("utf-8"))
            note_id = response.get('id', None)
            print(f"Session Note added sucessfully --> {note_id}")
            return True, note_id
        else:
            print(res.read().decode("utf-8"))
            print("Might be some issue with api please check")
            return False, None
    except Exception as e:
        print(f"Error creating note --> {e}")
        return False, None

def fetch_patient_activity(client_record_id):
    conn, headers = headers_and_connection_for_platform()
    conn.request("GET", f"/api/consultant/activity?limit=30&records={client_record_id}", '', headers)
    res = conn.getresponse()
    if res.status == 200:
        data = json.loads(res.read().decode("utf-8"))
        return data.get('items', [])  # Return the items or an empty list if no items
    else:
        print(f"Error fetching activities for client_record_id {client_record_id}: {res.read().decode('utf-8')}")
        return []

def update_order_note(consultant_id, content, client_record_id, template, form_request):
    try:
        note_id = form_request.order_note_id
        payload = json.dumps({
          "asConsultantId": consultant_id,
          "revision": 1,
          "clientRecordId": get_client_id_as_per_env(client_record_id),
          "name": template.get('name'),
          "notify": True,
          "sessionDate": datetime.utcnow().isoformat() + 'Z',
          "datePrepared": datetime.utcnow().isoformat() + 'Z',
          "content": content,
          "sign": False,
          "autoSaved": False,
          "completionStatus": "inprogress",
          "procedureCodes": [],
          "diagnosisCodes": [],
          "procedureCodesPublishStatus": "draft",
          "diagnosisCodesPublishStatus": "draft",
          "publishStatus": "published",
          "artifacts": [],
          "protocolIds": [],
          "labRequestIds": []
        })
        conn, headers = headers_and_connection_for_platform()
        conn.request("PUT", f"/api/consultant/sessionnotes/{note_id}?autosaved=false&resolve=true", payload, headers)
        res = conn.getresponse()
        if res.code == 200:
            response = json.loads(res.read().decode("utf-8"))
            note_id = response.get('id', None)
            print(f"Order Note update sucessfully --> {note_id}")
            return True, note_id
        else:
            print(res.read().decode("utf-8"))
            print("Might be some issue with api please check")
            return False, None
    except Exception as e:
        print(f"Error updating note --> {e}")
        return False, None

def create_order_note(consultant_id, content, client_record_id, template):
    try:
        payload = json.dumps({
          "asConsultantId": consultant_id,
          "revision": 1,
          "clientRecordId": get_client_id_as_per_env(client_record_id),
          "name": template.get('name'),
          "notify": True,
          "sessionDate": datetime.utcnow().isoformat() + 'Z',
          "datePrepared": datetime.utcnow().isoformat() + 'Z',
          "content": content,
          "sign": False,
          "autoSaved": False,
          "completionStatus": "inprogress",
          "procedureCodes": [],
          "diagnosisCodes": [],
          "procedureCodesPublishStatus": "draft",
          "diagnosisCodesPublishStatus": "draft",
          "publishStatus": "published",
          "artifacts": [],
          "protocolIds": [],
          "labRequestIds": []
        })
        conn, headers = headers_and_connection_for_platform()
        conn.request("POST", "/api/consultant/sessionnotes", payload, headers)
        res = conn.getresponse()
        if res.code == 200:
            response = json.loads(res.read().decode("utf-8"))
            note_id = response.get('id', None)
            print(f"Order Note added sucessfully --> {note_id}")
            return True, note_id
        else:
            print(res.read().decode("utf-8"))
            print("Might be some issue with api please check")
            return False, None
    except Exception as e:
        print(f"Error creating order note --> {e}")
        return False, None

def get_session_note(template_id):
    try:
        conn, headers = headers_and_connection_for_platform()
        headers['x-api-version'] = '5.1'
        conn.request("GET", f"/api/consultant/sessionnotes/{template_id}?resolve=true", '', headers)
        res = conn.getresponse()
        if res.code == 200:
            print(f"Session Note fetched sucessfully -->")
            return json.loads(res.read().decode("utf-8"))
        else:
            print("Might be some issue with api please check")
            return None
    except Exception as e:
        print(f"Error getting note --> {e}")
        return False

def create_invoice(form_request):
    from app.models.form_request import calculate_ic_package_amount
    from app.helpers.practice_better_helper import generate_invoice_summary, generate_email_invoice_summary
    try:
        client_record = form_request.client_record
        pharmacy, dose_dict, is_extended = get_pharmacy_and_dose_dict(form_request)

        if not pharmacy:
            state = client_record.profile.get('address', {}).get('region', '')
            return False, f"The invoice could not be created because there is no pharmacy available to deliver to the state --> {state}"

        consultant_id = form_request.user.pb_consultant_id
        package = form_request.package
        start_date = datetime.utcnow()
        date_str = datetime.now().strftime("%Y%m%d")
        formatted_time = start_date.strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        invoice_number = f"{client_record.first_name.upper()}{client_record.last_name.upper()}-{date_str}-{1:02d}"

        amount, email_amount = calculate_ic_package_amount(form_request)

        if email_amount <= 0 or amount <= 0:
            return False, f"Invoice not created because the amount is zero or negative."

        discount_data, data, total_amount = {}, {}, email_amount
        if form_request.discount_dict:
            data = form_request.discount_dict
            email_amount = email_amount - data.get('amount')
            discount_data = {
                "discountType": "amount",
                "discountDescription": data.get('code'),
                "discountAmount": {
                    "amount": data.get('amount') * 100,
                    "currency": "usd"
                }
            }

        summary, vials = generate_invoice_summary(form_request, pharmacy)
        payload = {
          "currency": "usd",
          "publishStatus": "published",
          "invoiceDate": formatted_time,
          "invoiceNumber": invoice_number,
          "billedTo": f"{client_record.first_name} {client_record.last_name}",
          "entityLinks": [
            {
              "type": "clientrecord",
              "id": get_client_id_as_per_env(form_request.client_record_id)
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
              "description": f"{form_request.medication}",
              "product": None
            } | discount_data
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
          "asConsultantId": "64421e701e1676acd798901c"
        }
        conn, headers = headers_and_connection_for_platform()
        conn.request("POST", "/api/consultant/payments/invoices", json.dumps(payload), headers)
        res = conn.getresponse()
        if res.code == 200:
            invoice_data = json.loads(res.read().decode("utf-8"))
            new_invoice_id = invoice_data.get('id')
            if form_request.pb_invoice and form_request.pb_invoice.pb_invoice_id:
                form_request.pb_invoice.pb_invoice_id = new_invoice_id
                db.session.commit()
            else:
                pb_invoice = PbInvoice(
                    form_request_id=form_request.id,
                    pb_invoice_id=new_invoice_id,
                    client_record_id=form_request.client_record_id,
                    date_created=datetime.utcnow(),
                    date_modified=datetime.utcnow(),
                    system_generated=True,
                    invoice_number=invoice_data.get('invoiceNumber')
                )
                db.session.add(pb_invoice)
                db.session.commit()
            send_invoice_email.apply_async(args=[form_request.id, pharmacy, total_amount, invoice_data, data, email_amount])
            return True , "Invoice created successfully"
        else:
            return False, "Might be some issue with invoice creating api please check"
    except Exception as e:
        return False, f"Error creating invoice --> {e}"

def create_renewal_invoice(renewal_request):
    try:
        package = renewal_request.package
        client_record = renewal_request.client_record
        if package.medication in LONGEVITY_MEDICATIONS_WITH_STACKS:
            amount, email_amount =  package.invoice_amount*100, package.invoice_amount
        else:
            amount, email_amount =  package.invoice_amount_boothwyn*100, package.invoice_amount_boothwyn
        start_date = datetime.utcnow()
        date_str = datetime.now().strftime("%Y%m%d")
        formatted_time = start_date.strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        invoice_number = f"{client_record.first_name.upper()}{client_record.last_name.upper()}-{date_str}-{1:02d}"
        payload = {
          "currency": "usd",
          "publishStatus": "published",
          "invoiceDate": formatted_time,
          "invoiceNumber": invoice_number,
          "billedTo": f"{client_record.first_name} {client_record.last_name}",
          "entityLinks": [
            {
              "type": "clientrecord",
              "id": get_client_id_as_per_env(renewal_request.client_record_id)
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
              "description": f"{package.medication}",
              "product": None
            }
          ],
          "managedBillingSettings": {
            "billingMode": "unmanaged"
          },
          "description": f"1 order of {package.medication}",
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
          "asConsultantId": "64421e701e1676acd798901c"
        }
        conn, headers = headers_and_connection_for_platform()
        conn.request("POST", "/api/consultant/payments/invoices", json.dumps(payload), headers)
        res = conn.getresponse()
        if res.code == 200:
            invoice_data = json.loads(res.read().decode("utf-8"))
            new_invoice_id = invoice_data.get('id')
            if renewal_request.pb_invoice_id:
                renewal_request.pb_invoice.pb_invoice_id = new_invoice_id
                renewal_request.status = "invoiced"
                db.session.commit()
            else:
                pb_invoice = PbInvoice(
                    pb_invoice_id=new_invoice_id,
                    client_record_id=renewal_request.client_record_id,
                    date_created=datetime.utcnow(),
                    date_modified=datetime.utcnow(),
                    system_generated=True,
                    invoice_number=invoice_data.get('invoiceNumber')
                )
                db.session.add(pb_invoice)
                db.session.commit()
                renewal_request.status = "invoiced"
                renewal_request.pb_invoice_id = pb_invoice.id
                db.session.commit()
            send_renewal_request_invoice_email.apply_async(args=[renewal_request.id, email_amount, invoice_data])
            return True , "Renewal Request Invoiced Successfully"
        else:
            return False, "Might be some issue with invoice creating api please check"
    except Exception as e:
        return False, f"Error creating invoice --> {e}"

def create_manual_invoice(client_record_id, form_request_id, medication, description, invoice_footer, amount):
    try:
        client_record = ClientRecord.query.get(client_record_id)
        amount, email_amount =  amount*100, amount
        start_date = datetime.utcnow()
        date_str = datetime.now().strftime("%Y%m%d")
        formatted_time = start_date.strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        invoice_number = f"{client_record.first_name.upper()}{client_record.last_name.upper()}-{date_str}-{1:02d}"
        payload = {
          "currency": "usd",
          "publishStatus": "published",
          "invoiceDate": formatted_time,
          "invoiceNumber": invoice_number,
          "invoiceFooter": invoice_footer,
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
          "description": description,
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
          "asConsultantId": "64421e701e1676acd798901c"
        }
        conn, headers = headers_and_connection_for_platform()
        conn.request("POST", "/api/consultant/payments/invoices", json.dumps(payload), headers)
        res = conn.getresponse()
        if res.code == 200:
            invoice_data = json.loads(res.read().decode("utf-8"))
            new_invoice_id = invoice_data.get('id')
            pb_invoice = PbInvoice(
                form_request_id=form_request_id,
                pb_invoice_id=new_invoice_id,
                client_record_id=client_record.id,
                date_created=datetime.utcnow(),
                date_modified=datetime.utcnow(),
                system_generated=True,
                invoice_number=invoice_data.get('invoiceNumber')
            )
            db.session.add(pb_invoice)
            db.session.commit()

            send_manual_invoice_email.apply_async(args=[client_record.id, medication, email_amount, invoice_data])
            return True , "Manual Invoice Created Successfully", new_invoice_id, str(pb_invoice.id), invoice_data
        else:
            return False, "Might be some issue with invoice creating api please check", "", {}
    except Exception as e:
        return False, f"Error creating invoice --> {e}", "", {}

def send_invoice(invoice_id):
    try:
        conn, headers = headers_and_connection_for_platform()
        conn.request("POST", f"/api/consultant/payments/invoices/{invoice_id}/publish?reminder=false&silent=false", '', headers)
        res = conn.getresponse()
        if res.code == 200:
            print(f"Invoice sent sucessfully")
        else:
            print("Might be some issue with sending invoice api please check")
    except Exception as e:
        print(f"Error sending invoice --> {e}")


def delete_session_note(note_id):
    try:
        conn, headers = headers_and_connection_for_platform()
        payload = json.dumps({"id": note_id})
        conn.request("DELETE", f"/api/consultant/sessionnotes/{note_id}", payload, headers)
        res = conn.getresponse()

        if res.status == 200:
            print("Session Note deleted successfully.")
            return True
        else:
            print(f"Error deleting Session Note with ID {note_id}: {res.read().decode('utf-8')}")
            return False
    except Exception as e:
        print(f"Error Occured---> {e}")

def delete_client_invoice(invoice_id):
    try:
        conn, headers = headers_and_connection_for_platform()
        payload = json.dumps({"id": invoice_id})
        conn.request("DELETE", f"/api/consultant/payments/invoices/{invoice_id}", payload, headers)
        res = conn.getresponse()

        if res.status == 200:
            print("Invoice deleted successfully.")
            return True
        else:
            print(f"Error deleting invoice with ID {invoice_id}: {res.read().decode('utf-8')}")
            return False
    except Exception as e:
        print(f"Error Occured---> {e}")

def create_client_package(client_record_id, pb_package, package_notes, start_date, form_request=None):
    from app.workers.jobs.google_sheet_job import update_ic_sheet_worker
    try:
        consultant_id = pb_package.get('consultant', '').get('id', None)
        courses = pb_package.get('courses')
        payload = json.dumps({
            "clientRecordId": get_client_id_as_per_env(client_record_id),
            "name": pb_package.get('name', ''),
            "packageId": pb_package.get('id', ''),
            "courses": [{"courseId": course['course']['id']} for course in courses],
            "services": [],
            "teamBookingEnabled": False,
            "restrictBookingFreq": False,
            "expiryDate": (start_date + relativedelta(years=2)).isoformat() + 'Z',
            "notes": package_notes,
            "asConsultantId": consultant_id,
            "notify": False
        })
        conn, headers = headers_and_connection_for_platform()
        conn.request("POST", "/api/consultant/packages/instances", payload, headers)
        res = conn.getresponse()
        if res.code == 200:
            package = json.loads(res.read().decode("utf-8"))
            print(f"Package created sucessfully")
            if form_request:
                update_ic_sheet_worker.apply_async(args=[form_request.id,'Package', 'has_package'])
            return True, package
        else:
            print("Might be some issue with api please check")
            return False, {}
    except Exception as e:
        print(f"Error creating package --> {e}")
        return False, {}

def create_payment_plan(client_record, pb_package_id, pb_package_name, start_date, consultant_id, recurring_amount, start_amount = None, form_request = None):
    from app.workers.jobs.google_sheet_job import update_ic_sheet_worker
    try:
        if start_amount:
            installments, recurrence_options = create_schedule(start_date, recurring_amount, start_amount)
        else:
            installments, recurrence_options = create_schedule(start_date, recurring_amount)

        payload = {
          "object": "recurringpaymentautomation",
          "name": f"{client_record.first_name} {client_record.last_name} - {pb_package_name} Payment Plan",
          "description": f"{pb_package_name} purchased on {start_date.strftime('%Y-%m-%d')}",
          "linkedEntityId": pb_package_id,
          "paymentMode": "chargeorinvoice",
          "adjustForStandalonePayments": True,
          "startDate": start_date.strftime('%Y-%m-%dT%H:%M:%S.000Z'),
          "startTime": "9:00:00",
          "entityLinks": [
            {
              "type": "clientrecord",
              "id": get_client_id_as_per_env(client_record.id)
            },
            {
              "type": "clientpackageinstance",
              "id": pb_package_id
            }
          ],"managedBillingSettings": {
            "billingMode": "unmanaged"
          },
          "recurrenceOptions": recurrence_options.get('recurrenceOptions'),
          "installments": installments['installments'],
          "recurringCharge": {
            "amount": int(recurring_amount * 100),
            "currency": "usd"
          },
          "notify": False,
          "asConsultantId": consultant_id,
          "expiryDate": (start_date + relativedelta(years=2)).strftime('%Y-%m-%dT%H:%M:%S.000Z')
        }

        if start_amount:
            payload['startingBalance'] = { "amount": int(start_amount * 100), "currency": "usd" }
            payload['installmentType'] = 'balance'
        else:
            payload['installmentType'] = 'ongoing'

        conn, headers = headers_and_connection_for_platform()
        conn.request("POST", "/api/consultant/automations", json.dumps(payload), headers)
        res = conn.getresponse()
        if res.code == 200:
            print(f"Payment Plan created sucessfully")
            if form_request:
                update_ic_sheet_worker.apply_async(args=[form_request.id, 'PP created', 'has_pp'])
            return json.loads(res.read().decode("utf-8")), payload
        else:
            print("Might be some issue with api please check")
            return None, None
    except Exception as e:
        print(f"Error creating payment plan --> {e}")
        return False, False

def create_schedule(start_date, recurring_amount, start_amount=None):
    try:
        formatted_time = start_date.strftime('%Y%m%dT%H%M%SZ')
        if start_amount:
            payload = {
              "startingBalance": {
                "amount": int(start_amount * 100),
                "currency": "usd"
              },
              "recurringCharge": {
                "amount": int(recurring_amount * 100),
                "currency": "usd"
              },
              "installmentType": "balance",
              "recurrenceOptions": {
                "recurrenceRule": f"DTSTART:{formatted_time}\nRRULE:FREQ=MONTHLY;INTERVAL=1;BYMONTHDAY={start_date.strftime('%d')}",
                "startDate": start_date.strftime('%Y-%m-%dT%H:%M:%S.000Z'),
                "startTime": {
                  "meridiem": "am",
                  "hours": 9,
                  "minutes": 0,
                  "seconds": 0
                },
              },
              "startDate": start_date.strftime('%Y-%m-%dT%H:%M:%S.000Z'),
            }
        else:
            payload = {
              "recurringCharge": {
                "amount": int(recurring_amount * 100),
                "currency": "usd"
              },
              "installmentType": "ongoing",
              "recurrenceOptions": {
                "recurrenceRule": f"DTSTART:{formatted_time}\nRRULE:FREQ=MONTHLY;INTERVAL=1;BYMONTHDAY={start_date.strftime('%d')}",
                "startDate": start_date.strftime('%Y-%m-%dT%H:%M:%S.000Z'),
                "startTime": {
                  "meridiem": "am",
                  "hours": 9,
                  "minutes": 0,
                  "seconds": 0
                },
                # "endDay": start_date.strftime('%Y-%m-%d')
              },
              "startDate": start_date.strftime('%Y-%m-%dT%H:%M:%S.000Z'),
              "occurrenceStartDate": start_date.strftime('%Y-%m-%dT%H:%M:%S.000Z')
            }
        print(payload)
        conn, headers = headers_and_connection_for_platform()
        conn.request("POST", "/api/consultant/recurringpayments/schedule", json.dumps(payload), headers)
        res = conn.getresponse()
        if res.code == 200:
            print(f"Schedule created sucessfully")
            return json.loads(res.read().decode("utf-8")), payload
        else:
            print("Might be some issue with api please check")
            return None
    except Exception as e:
        print(f"Error creating schedule --> {e}")
        return False

def send_followup_form(client_id, consultant_id):
    conn, headers = headers_and_connection_for_platform()
    payload = {
      "formIds": [
        "6517100f59761126ff10ba53"
      ],
      "asConsultantId": consultant_id,
      "clientRecordId": client_id
    }
    conn.request("POST", "/api/consultant/formrequests", json.dumps(payload), headers)
    res = conn.getresponse()
    if res.code == 202:
        print(res.read())
        print("Send sucessfully.")
        return True
    else:
        print(res.read())
        print("Error while sending form")
        return False

def get_consultant_packages(consultant_id):
    try:
        conn, headers = headers_and_connection_for_platform()
        headers['x-api-version'] = '3.7'
        conn.request("GET", f"/api/consultant/packages?as_consultant={consultant_id}", '', headers)
        res = conn.getresponse()
        if res.code == 200:
            print(f"Packages fetched sucessfully")
            data = json.loads(res.read().decode("utf-8"))
            packages = data.get('items')
            for package in packages:
                package = PbPackage.find_or_create(package)
                if package:
                    print(f"Package processed sucessfully. -> {package.id}")
                else:
                    print("Might be some issue with api please check")
        else:
            print("Might be some issue with api please check")
            return False
    except Exception as e:
        print(f"Error fetching Packages --> {e}")
        return False

def mark_task_complete(task_id):
    try:
        conn, headers = headers_and_connection_for_platform()
        conn.request("PUT", f"/api/consultant/reminders/{task_id}/complete", '', headers)
        res = conn.getresponse()
        if res.code == 202:
            print('Task marked completed sucessfully.')
        else:
            print('Might be some issue while marking.')
    except Exception as e:
        print(f"Error marking task --> {e}")
        return False

def get_pb_tasks(consultant_id=None):
    try:
        conn, headers = headers_and_connection_for_platform()
        # headers['x-api-version'] = '3.7'
        conn.request("GET", f"/api/consultant/reminders?as_consultant={consultant_id}", '', headers)
        res = conn.getresponse()
        if res.code == 200:
            print(f"Tasks fetched sucessfully")
            data = json.loads(res.read().decode("utf-8"))
            tasks = data.get('items')
            for task in tasks:
                task = PbTask.find_or_create(task)
                if task:
                    print(f"Tasks processed sucessfully. -> {task.id}")
                else:
                    print("Might be some issue with api please check")
        else:
            print("Might be some issue with api please check")
            return False
    except Exception as e:
        print(f"Error fetching Tasks --> {e}")
        return False

def create_activity_note(client_record_id, note):
    try:
        payload = json.dumps({
          "dateCreated": datetime.utcnow().isoformat() + 'Z',
          "clientRecordId": client_record_id,
          "note": note
        })
        conn, headers = headers_and_connection_for_platform()
        conn.request("POST", "/api/consultant/activity", payload, headers)
        res = conn.getresponse()
        if res.code == 200:
            print(f"Note added sucessfully --> {note}")
        else:
            print("Might be some issue with api please check")
    except Exception as e:
        print(f"Error creating note --> {e}")
        return False

def get_clients(page_number):
    try:
        conn, headers = headers_and_connection()
        conn.request("GET", f"/consultant/records?details=true&limit=100&skip={page_number * 100}", '', headers)
        res = conn.getresponse()
        data = json.loads(res.read())
        print(f"Records left for refereshing --> {data['count']}")
        return data['items'], data['hasMore']
    except Exception as e:
        print(f"Error fetching clients on page {page_number}: {e}")
        return [], False

def get_client(client_id):
    try:
        conn, headers = headers_and_connection()
        conn.request("GET", f"/consultant/records/{client_id}", '', headers)
        res = conn.getresponse()
        client = json.loads(res.read())
        print(f"Get data for --> {client_id}")
        client = find_or_create_client_record(client)
        print(f"New ClientRecord created sucessfully --> {client.id}")
        return client
    except Exception as e:
        print(f"Error fetching client for {client_id} --> {e}")
        return None

def get_invoice_internal(invoice_id):
    try:
        conn, headers = headers_and_connection_for_platform()
        conn.request("GET", f"/api/consultant/payments/invoices/{invoice_id}", '', headers)
        res = conn.getresponse()
        invoice = json.loads(res.read())
        if res.status == 200:
            return True, invoice
        else:
            return False, invoice
    except Exception as e:
        print(f"Error fetching invoice for {invoice_id} --> {e}")
        return False, {}

def get_sessions(page_number):
    try:
        # created_gte = (datetime.utcnow() - timedelta(days=1)).isoformat()
        # created_lte = (datetime.utcnow() + timedelta(days=10)).isoformat() + 'Z'
        conn, headers = headers_and_connection()
        conn.request("GET", f"/consultant/sessions?limit=100&skip={page_number * 100}", '', headers)
        res = conn.getresponse()
        data = json.loads(res.read())
        print(f"Sessions left for refereshing --> {data['count']}")
        return data['items'], data['hasMore']
    except Exception as e:
        print(f"Error fetching sessions on page {page_number}: {e}")
        return [], False

def get_sessions_for_client(page_number, client_record_id):
    try:
        conn, headers = headers_and_connection()
        conn.request("GET", f"/consultant/sessions?records={client_record_id}&limit=100&skip={page_number * 100}", '', headers)
        res = conn.getresponse()
        data = json.loads(res.read())
        print(f"Sessions left for refereshing --> {data['count']}")
        return data['items'], data['hasMore']
    except Exception as e:
        print(f"Error fetching sessions on page {page_number}: {e}")
        return [], False

def get_session(session_id):
    try:
        conn, headers = headers_and_connection_for_platform()
        conn.request("GET", f"/api/consultant/sessions/{session_id}", '', headers)
        res = conn.getresponse()
        data = json.loads(res.read())

        if res.status == 200:
            return "exists", data
        elif res.status == 404:
            return "not_found", data
        else:
            print(f"API error {res.status} for session {session_id}")
            return "error", data
    except Exception as e:
        print(f"Exception fetching session {session_id}: {e}")
        return "error", None

def get_client_sessions(client_record_id):
    try:
        conn, headers = headers_and_connection()
        current_date = datetime.now().strftime('%Y-%m-%d')
        consultant_cancelled = 'false'
        limit = 50
        link_records = 'true'
        notes = 'true'
        status = 'unconfirmed,confirmed'
        query_params = [
            f"records={client_record_id}",
            f"consultantcancelled={consultant_cancelled}",
            f"date_gte={current_date}",
            f"limit={limit}",
            f"linkrecords={link_records}",
            f"notes={notes}",
            f"status={status}"
        ]
        query_string = '&'.join(query_params)
        conn.request("GET", f"/consultant/sessions?{query_string}", '', headers)
        res = conn.getresponse()
        data = json.loads(res.read())
        print(f"Client Sessions left for refreshing --> {data['count']}, Has More --> {data['hasMore']}")
        return data['items']
    except Exception as e:
        print(f"Error fetching client sessions on page: {e}")
        return [], False

# def get_session(session_id):
#     try:
#         conn, headers = headers_and_connection()
#         conn.request("GET", f"/consultant/sessions/{session_id}", '', headers)
#         res = conn.getresponse()
#         session = json.loads(res.read())
#         print(f"Get data for --> {session_id}")
#     except Exception as e:
#         print(f"Error fetching client for {session_id} --> {e}")
#         return None

def refresh_practice_better_auth_token():
    try:
        conn = http.client.HTTPSConnection(API_ENDPOINT)
        payload = f"client_id={client_id}&client_secret={client_secret}"
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        conn.request("POST", "/oauth2/token", payload, headers)
        res = conn.getresponse()
        data = res.read()
        token = json.loads(data)['access_token']
        settings.REDIS_CLIENT.set("PRACTICE_BETTER_TOKEN", token)
        print("Token refreshed successfully")
    except Exception as e:
        print(f"Error refreshing token: {e}")

def headers_and_connection():
    try:
        conn = http.client.HTTPSConnection(API_ENDPOINT)
        token = settings.REDIS_CLIENT.get("PRACTICE_BETTER_TOKEN").decode('utf-8')
        if not token:
            raise Exception("No token found in Redis.")
        headers = {"Authorization": f"Bearer {token}"}
        return conn, headers
    except Exception as e:
        print(f"An error occurred: {e}")
        return None, None

def headers_and_connection_for_platform():
    try:
        conn = http.client.HTTPSConnection(PLATFORM_ENDPOINT)
        token = settings.REDIS_CLIENT.get("PRACTICE_BETTER_TOKEN").decode('utf-8')
        if not token:
            raise Exception("No token found in Redis.")
        headers = {
                    'Content-Type': 'application/json',
                    'Accept': 'application/json',
                    'Authorization': f"Bearer {token}",
                }
        return conn, headers
    except Exception as e:
        print(f"An error occurred: {e}")
        return None, None

def deactivate_client(client_record_id):
    conn, headers = headers_and_connection_for_platform()
    conn.request("POST", f"/api/consultant/records/{client_record_id}/activation?activated=false", '', headers)
    res = conn.getresponse()
    if res.status == 200:
        return True
    else:
        return False

def activate_client(client_record_id):
    conn, headers = headers_and_connection_for_platform()
    conn.request("POST", f"/api/consultant/records/{client_record_id}/activation?activated=true", '', headers)
    res = conn.getresponse()
    if res.status == 200:
        return True
    else:
        return False

def delete_form_request(form_id):
    conn, headers = headers_and_connection_for_platform()
    conn.request("DELETE", f"/api/consultant/formrequests/{form_id}", '', headers)
    res = conn.getresponse()
    if res.status == 200:
        return True
    else:
        return False

def get_form_request(form_id):
    conn, headers = headers_and_connection_for_platform()
    headers['x-api-version'] = '5.9'
    conn.request("GET", f"/api/consultant/formrequests/{form_id}", '', headers)
    res = conn.getresponse()
    form = json.loads(res.read())
    if res.status == 200:
        return True, form
    else:
        return False, {}

def check_if_invoice_is_unpaid_on_pb(invoice_id):
    try:
        conn, headers = headers_and_connection()
        conn.request("GET", f"/consultant/payments/invoices/{invoice_id}", '', headers)
        res = conn.getresponse()
        invoice = json.loads(res.read())
        print(f"Get data for --> {invoice_id}")
        if invoice.get('paymentStatus') == 'unpaid':
            print(f"Invoice UnPaid --> {invoice_id}")
            return True
        else:
            print(f"Invoice Paid --> {invoice_id}")
            return False
    except Exception as e:
        print(f"Error fetching invoice for {invoice_id} --> {e}")
        return False

def get_invoice_status(invoice_id):
    try:
        conn, headers = headers_and_connection()
        conn.request("GET", f"/consultant/payments/invoices/{invoice_id}", '', headers)
        res = conn.getresponse()
        invoice = json.loads(res.read())
        print(f"Get data for --> {invoice_id}")
        if invoice.get('paymentStatus') == 'paid':
            print(f"Invoice Paid --> {invoice_id}")
            return True, invoice
        else:
            print(f"Invoice UnPaid --> {invoice_id}")
            return False, invoice
    except Exception as e:
        print(f"Error fetching invoice for {invoice_id} --> {e}")
        return False, {}

def get_invoice(invoice_id):
    try:
        conn, headers = headers_and_connection()
        conn.request("GET", f"/consultant/payments/invoices/{invoice_id}", '', headers)
        res = conn.getresponse()
        invoice = json.loads(res.read())
        if res.status == 200:
            return True, invoice
        else:
            return False, invoice
    except Exception as e:
        print(f"Error fetching invoice for {invoice_id} --> {e}")
        return False, {}

def get_client_invoices(client_record_id):
    try:
        conn, headers = headers_and_connection()
        conn.request("GET", f"/consultant/payments/invoices?records={client_record_id}", '', headers)
        res = conn.getresponse()
        data = json.loads(res.read())
        return data['items'], data['hasMore']
    except Exception as e:
        print(f"Error fetching invoices on page: {e}")
        return [], False

def get_invoices(page_number):
    try:
        invoicedate_gte = (datetime.utcnow() - timedelta(days=60)).isoformat()
        invoicedate_lte = datetime.utcnow().isoformat()
        conn, headers = headers_and_connection()
        conn.request("GET", f"/consultant/payments/invoices?invoicedate_gte={invoicedate_gte}&invoicedate_lte={invoicedate_lte}&limit=100&skip={page_number * 100}", '', headers)
        res = conn.getresponse()
        data = json.loads(res.read())
        return data['items'], data['hasMore']
    except Exception as e:
        print(f"Error fetching invoices on page: {e}")
        return [], False


def get_form_requests(page_number):
    try:
        created_gte = (datetime.utcnow() - timedelta(days=30)).isoformat() + 'Z'
        created_lte = datetime.utcnow().isoformat() + 'Z'
        conn, headers = headers_and_connection()
        conn.request("GET", f"/consultant/formrequests?created_gte={created_gte}&created_lte={created_lte}&limit=100&skip={page_number * 100}", '', headers)
        res = conn.getresponse()
        data = json.loads(res.read())
        print(f"Records left for refereshing --> {data['count']}")
        return data['items'], data['hasMore']
    except Exception as e:
        print(f"Error fetching form requests on page {page_number}: {e}")
        return [], False

def get_client_tags(page_number):
    try:
        conn, headers = headers_and_connection()
        conn.request("GET", f"/tags?limit=100&skip={page_number * 100}", '', headers)
        res = conn.getresponse()
        data = json.loads(res.read())
        print(data)
        print(f"Records left for refereshing --> {data['count']}")
        return data['items'], data['hasMore']
    except Exception as e:
        print(f"Error fetching tags on page {page_number}: {e}")
        return [], False

def get_client_form_requests(page_number, client_record_id):
    try:
        conn, headers = headers_and_connection()
        conn.request("GET", f"/consultant/formrequests?records={client_record_id}&limit=100&skip={page_number * 100}", '', headers)
        res = conn.getresponse()
        data = json.loads(res.read())
        print(f"Records left for refereshing --> {data['count']}")
        return data['items'], data['hasMore']
    except Exception as e:
        print(f"Error fetching form requests on page {page_number}: {e}")
        return [], False

def get_pb_client_packages(page_number):
    try:
        conn, headers = headers_and_connection()
        conn.request("GET", f"/consultant/packages/instances?limit=100&skip={page_number * 100}", '', headers)
        res = conn.getresponse()
        data = json.loads(res.read())
        print(f"Records left for refereshing --> {data['count']}")
        return data['items'], data['hasMore']
    except Exception as e:
        print(f"Error fetching form client packages on page {page_number}: {e}")
        return [], False

def get_pb_client_payment_plans(client_record_id):
    try:
        conn, headers = headers_and_connection_for_platform()
        conn.request("GET", f"/api/consultant/automations?links=clientrecord:{client_record_id}&sort=date_desc&types=recurringpaymentautomation&limit=100", '', headers)
        res = conn.getresponse()
        data = json.loads(res.read().decode("utf-8"))
        print(f"Records left for refereshing --> {data['count']}")
        return data['items'], data['hasMore']
    except Exception as e:
        print(f"Error fetching form client payment plans: {e}")
        return [], False

def sync_invoices():
    page_number = 0
    has_more = True
    while has_more:
        invoices, has_more = get_invoices(page_number)
        for invoice in invoices:
            pb_invoice = PbInvoice.find_or_create(invoice)
            if pb_invoice:
               print(f"PbInvoice ID: {pb_invoice.id} has been processed.")
        page_number += 1

def sync_ic_invoices():
    today = datetime.today()
    ten_days_ago = today - timedelta(days=10)
    ten_days_later = today + timedelta(days=10)

    invoices = PbInvoice.query.filter(
        PbInvoice.form_request_id.isnot(None),
        PbInvoice.date_created.between(ten_days_ago, ten_days_later),
        PbInvoice.status == "unpaid"
    ).all()

    for invoice in invoices:
        status, pb_invoice = get_invoice(invoice.pb_invoice_id)
        if status:
            print(f"ClientRecord {invoice.client_record_id} and form {invoice.form_request_id} validated successfully.")
        else:
            form_request = FormRequest.query.filter_by(id=invoice.form_request_id).first()
            if form_request:
                form_request.pb_invoice = None
                db.session.commit()
                print(f"Update Association for ClientRecord {invoice.client_record_id} and form {invoice.form_request_id}")

def sync_pb_client_packages():
    page_number = 0
    has_more = True
    print("Refreshing token to fetch")
    while has_more:
        pb_client_packages, has_more = get_pb_client_packages(page_number)
        for pb_client_package in pb_client_packages:
            pb_client_package = PbClientPackage.find_or_create(pb_client_package)
            if pb_client_package:
               print(f"PbClientPackage ID: {pb_client_package.id} has been processed.")
        page_number += 1

def sync_sessions():
    page_number = 0
    has_more = True
    while has_more:
        sessions, has_more = get_sessions(page_number)
        for session in sessions:
            pb_session = PbSession.find_or_create(session)
            if pb_session:
               print(f"PbSession ID: {pb_session.id} has been processed.")
        page_number += 1

def sync_sessions_for_client(client_record_id):
    page_number = 0
    has_more = True
    while has_more:
        sessions, has_more = get_sessions_for_client(page_number, client_record_id)
        for session in sessions:
            pb_session = PbSession.find_or_create(session)
            if pb_session:
               print(f"PbSession ID: {pb_session.id} has been processed.")
        page_number += 1


def sync_client_form_requests(client_record_id):
    page_number = 0
    has_more = True
    client_record = ClientRecord.query.get(client_record_id)
    if not client_record:
        client_record = get_client(client_record_id)

    print(f"Checking IC for {client_record.first_name} {client_record.last_name}")
    while has_more:
        forms, has_more = get_client_form_requests(page_number, client_record.id)
        for form in forms:
            form_id = form.get('form', '').get('id', '')
            print(form_id)
            if not form_id:
                continue

            if form_id in IC_FORMS_IDS:
                form_request = FormRequest.find_or_create(form)
                process_form_with_ai_ic(form_request.id) if form_request else None
        page_number += 1


def sync_form_requests_vf_for_client(client_record_id):
    page_number = 0
    has_more = True
    while has_more:
        forms, has_more = get_client_form_requests(page_number, client_record_id)
        for form in forms:
            form_id = form.get('form', '').get('id', '')
            print(form_id)
            if not form_id:
                continue
            if form_id == "6517100f59761126ff10ba53" or form_id == "682778c49619e0b1d92cd376":
                virtual_follow_up = VirtualFollowUp.find_or_create(form)
                if virtual_follow_up:
                    process_form_with_ai_vf(virtual_follow_up.id)
                    if  not virtual_follow_up.pb_session:
                        assign_pb_session_to_vitual_followup(virtual_follow_up.id)
        page_number += 1


def sync_form_requests(sync_form_id = None):
    page_number = 0
    has_more = True
    while has_more:
        forms, has_more = get_form_requests(page_number)
        for form in forms:
            form_id = form.get('form', '').get('id', '')
            print(form_id)
            if not form_id:
                continue
            if sync_form_id:
                if form_id == sync_form_id and form_id in IC_FORMS_IDS:
                    form_request = FormRequest.find_or_create(form)
                    if form_request:
                        process_form_with_ai_ic(form_request.id)
                        if not form_request.pb_session:
                            assign_pb_session_to_form_request(form_request.id)
                elif form_id == sync_form_id:
                    virtual_follow_up = VirtualFollowUp.find_or_create(form)
                    if virtual_follow_up:
                        process_form_with_ai_vf(virtual_follow_up.id)
                        if  not virtual_follow_up.pb_session:
                            assign_pb_session_to_vitual_followup(virtual_follow_up.id)
            else:
                if form_id in IC_FORMS_IDS:
                    form_request = FormRequest.find_or_create(form)
                    if form_request:
                        process_form_with_ai_ic(form_request.id)
                        if not form_request.pb_session:
                            assign_pb_session_to_form_request(form_request.id)
                elif form_id == "6517100f59761126ff10ba53" or form_id == "682778c49619e0b1d92cd376":
                    virtual_follow_up = VirtualFollowUp.find_or_create(form)
                    if virtual_follow_up:
                        process_form_with_ai_vf(virtual_follow_up.id)
                        if  not virtual_follow_up.pb_session:
                            assign_pb_session_to_vitual_followup(virtual_follow_up.id)
        page_number += 1

def sync_client_records():
    page_number = 0
    has_more = True
    while has_more:
        clients, has_more = get_clients(page_number)
        for client in clients:
            find_or_create_client_record(client)
        page_number += 1
    print("Clients saved to database successfully")


def create_one_time_client_package(
    client_record_id, pb_package, package_notes, start_date
):
    try:
        consultant_id = pb_package.get("consultant", "").get("id", None)
        courses = pb_package.get("courses")
        payload = json.dumps(
            {
                "clientRecordId": get_client_id_as_per_env(client_record_id),
                "name": pb_package.get("name", ""),
                "packageId": pb_package.get("id", ""),
                "courses": [{"courseId": course["course"]["id"]} for course in courses],
                "services": [],
                "teamBookingEnabled": False,
                "restrictBookingFreq": False,
                "expiryDate": (start_date + relativedelta(years=2)).isoformat() + "Z",
                "notes": package_notes,
                "asConsultantId": consultant_id,
                "notify": False,
            }
        )
        conn, headers = headers_and_connection_for_platform()
        conn.request("POST", "/api/consultant/packages/instances", payload, headers)
        res = conn.getresponse()
        if res.code == 200:
            package = json.loads(res.read().decode("utf-8"))
            print(f"Package created sucessfully")
            return True, package
        else:
            print("Might be some issue with api please check")
            return False, {}
    except Exception as e:
        print(f"Error creating package --> {e}")
        return False, {}


def create_one_time_payment_plan(
    client_record,
    pb_package_id,
    pb_package_name,
    start_date,
    consultant_id,
    recurring_amount,
    start_amount=None,
):
    try:
        if start_amount:
            installments, recurrence_options = create_schedule(
                start_date, recurring_amount, start_amount
            )
        else:
            installments, recurrence_options = create_schedule(
                start_date, recurring_amount
            )

        payload = {
            "object": "recurringpaymentautomation",
            "name": f"{client_record.first_name} {client_record.last_name} - {pb_package_name} Payment Plan",
            "description": f"{pb_package_name} purchased on {start_date.strftime('%Y-%m-%d')}",
            "linkedEntityId": pb_package_id,
            "paymentMode": "chargeorinvoice",
            "adjustForStandalonePayments": True,
            "startDate": start_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "startTime": "9:00:00",
            "entityLinks": [
                {
                    "type": "clientrecord",
                    "id": get_client_id_as_per_env(client_record.id),
                },
                {"type": "clientpackageinstance", "id": pb_package_id},
            ],
            "managedBillingSettings": {"billingMode": "unmanaged"},
            "recurrenceOptions": recurrence_options.get("recurrenceOptions"),
            "installments": installments["installments"],
            "recurringCharge": {
                "amount": int(recurring_amount * 100),
                "currency": "usd",
            },
            "notify": False,
            "asConsultantId": consultant_id,
            "expiryDate": (start_date + relativedelta(years=2)).strftime(
                "%Y-%m-%dT%H:%M:%S.000Z"
            ),
        }

        if start_amount:
            payload["startingBalance"] = {
                "amount": int(start_amount * 100),
                "currency": "usd",
            }
            payload["installmentType"] = "balance"
        else:
            payload["installmentType"] = "ongoing"

        conn, headers = headers_and_connection_for_platform()
        conn.request(
            "POST", "/api/consultant/automations", json.dumps(payload), headers
        )
        res = conn.getresponse()
        if res.code == 200:
            print(f"Payment Plan created sucessfully")
            return True, json.loads(res.read().decode("utf-8"))
        else:
            print("Might be some issue with api please check")
            return False, None
    except Exception as e:
        print(f"Error creating payment plan --> {e}")
        return False, None

      
def delete_payment_plan(plan_id):
    try:
        conn, headers = headers_and_connection_for_platform()
        conn.request("DELETE", f"/api/consultant/automations/{plan_id}", '', headers)
        res = conn.getresponse()
        if res.code == 200:
            return True
        else:
            return False
    except Exception as e:
        print(f"Error in deleting payment plan: {e}")
        return False

def cancel_payment_plan(plan_id):
    try:
        conn, headers = headers_and_connection_for_platform()
        conn.request("PUT", f"/api/consultant/automations/{plan_id}/status?status=cancelled", '', headers)
        res = conn.getresponse()
        if res.code == 202:
            return True
        else:
            return False
    except Exception as e:
        print(f"Error in deleting payment plan: {e}")
        return False

def unenroll_client_from_program(program_id, client_record_id):
    try:
        client_record_id = get_client_id_as_per_env(client_record_id)
        conn, headers = headers_and_connection_for_platform()
        conn.request(
            "DELETE",
            f"/api/consultant/courses/{program_id}/enrollments?purgechat=true&purgechatmessages=false&purgesessionenrollments=false&recordId={client_record_id}",
            "",
            headers,
        )
        res = conn.getresponse()
        if res.code == 200:
            print(
                f"Client {client_record_id} unenrolled from program {program_id} successfully"
            )
            return True
        else:
            print(
                f"Error unenrolling client {client_record_id} from program {program_id}: {res.code} {res.reason}"
            )
            return False
    except Exception as e:
        print(
            f"Error unenrolling client {client_record_id} from program {program_id}: {e}"
        )
        return False
