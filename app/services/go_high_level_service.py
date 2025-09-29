import os
import json
import requests
from app.models import ClientRecord, VirtualFollowUp, Order
from config import settings, Config
from app.database import db
from app.helpers.logs_helper import create_email_log

location_id = os.getenv("GO_HIGH_LEVEL_LOCATION_ID")
client_id = os.getenv("GO_HIGH_LEVEL_CLIENT_ID")
client_secret = os.getenv("GO_HIGH_LEVEL_CLIENT_SECRET")
redirect_uri = os.getenv("GO_HIGH_LEVEL_REDIRECT_URI")
support_contact_id = os.getenv("CUSTOMER_SUPORT_CONTACT_ID")

def get_ghl_id_as_per_env(go_high_level_id):
    if Config.is_production():
        return go_high_level_id
    else:
        return "q3NrcHzKsV15DIjMK5mO"

def get_access_token():
    go_high_level_creds = settings.REDIS_CLIENT.get("GO_HIGH_LEVEL_CREDS")
    access_token = json.loads(go_high_level_creds)['access_token']
    refresh_token = json.loads(go_high_level_creds)['refresh_token']
    return access_token, refresh_token

def headers():
    access_token, refresh_token = get_access_token()
    return {
        'Accept': 'application/json',
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json',
        'Version': '2021-07-28'
    }

def headers_for_token():
    return {
        'Accept': 'application/json',
        'Content-Type': 'application/x-www-form-urlencoded'
    }

def get_access_token_by_refresh_token():
    access_token, refresh_token = get_access_token()
    url = "https://services.leadconnectorhq.com/oauth/token"
    payload = {
        'client_id': client_id,
        'client_secret': client_secret,
        'grant_type': 'refresh_token',
        'refresh_token': refresh_token,
        'user_type': 'Location',
        'redirect_uri': redirect_uri
    }
    response = requests.post(url, headers=headers_for_token(), data=payload)
    if response.status_code == 200:
        token_data = response.json()
        settings.REDIS_CLIENT.set("GO_HIGH_LEVEL_CREDS", json.dumps(token_data))
        return True
    else:
        print(f"Error refreshing token: {response.status_code} - {response.text}")
        return False

def get_oauth_token(auth_code):
    url = "https://services.leadconnectorhq.com/oauth/token"
    payload = {
        'client_id': client_id,
        'client_secret': client_secret,
        'grant_type': 'authorization_code',
        'code': auth_code,
        'user_type': 'Location',
        'redirect_uri': redirect_uri
    }
    response = requests.post(url, headers=headers_for_token(), data=payload)
    if response.status_code == 200:
        token_data = response.json()
        settings.REDIS_CLIENT.set("GO_HIGH_LEVEL_CREDS", json.dumps(token_data))
        return True
    else:
        print(f"Error getting OAuth token: {response.status_code} - {response.text}")
        return False

def fetch_all_contacts():
    next_page_url = f'https://services.leadconnectorhq.com/contacts/?locationId={location_id}&limit=100'
    while next_page_url:
        response = requests.get(next_page_url, headers=headers())
        data = response.json()
        contacts = data.get('contacts', [])

        for contact in contacts:
            email = contact.get('email', None)
            if email:
                client = ClientRecord.query.filter_by(email=email).first()
                if client:
                    client.go_high_level_id = contact.get('id', None)
                    db.session.commit()
                    print(f"ClientRecord Updated --> {email} {client.id}")
                else:
                    print(f"No ClientRecord found with email --> {email} ")
            else:
                print('NO EMAIL FOUND')
        next_page_url = data.get('meta', {}).get('nextPageUrl', None)

def fetch_and_update_contact_id_by_email(email):
    try:
        url = f'https://services.leadconnectorhq.com/contacts/'
        params = {
            'locationId': location_id,
            'query': email,
            'limit': 1
        }
        response = requests.get(url, headers=headers(), params=params)
        response.raise_for_status()  # Raise exception for HTTP errors
        data = response.json()
        contacts = data.get('contacts', [])
        if not contacts:
            return None

        contact_id = contacts[0].get('id')
        client = ClientRecord.query.filter_by(email=email).first()
        if client:
            client.go_high_level_id = contact_id
            db.session.commit()
            print(f"ClientRecord Updated --> {email} {client.id}")
        return contact_id
    except requests.exceptions.RequestException as e:
        print(f"Error fetching contact: {str(e)}")
        return None

def send_email(contact_id, template_id, subject, order=None, next_session_date=None, vf_form_id=None):
    contact_id = get_ghl_id_as_per_env(contact_id)
    update_contact_custom_fields(contact_id, order, next_session_date, vf_form_id)
    url = "https://services.leadconnectorhq.com/conversations/messages"
    payload = json.dumps({
        "type": "Email",
        "contactId": contact_id,
        "templateId": template_id,
        "subject": subject,
    })
    response = requests.request("POST", url, headers=headers(), data=payload)
    if response.status_code == 201:
        return True, json.loads(response.text)
    elif response.status_code == 400:
        return False, json.loads(response.text)
    else:
        return False, ""

def task_email_trigger_ic(client, form):
    message = create_email_content(client.to_dict(), form.to_dict())
    url = "https://services.leadconnectorhq.com/conversations/messages"
    payload = json.dumps({
        "type": "Email",
        "contactId": support_contact_id,
        "subject" : "New Initial Consultation Form Created for Client",
        "html": message,

    })
    response = requests.request("POST", url, headers=headers(), data=payload)
    if response.status_code == 201:
        response = json.loads(response.text)
        create_email_log(client.id, response.get('messageId', 'N/A'), 'Sent', 'Initial Consultation Task Email', response, body=message)
    else:
        response = json.loads(response.text)
        create_email_log(client.id, response.get('messageId', 'N/A'), 'Failed', 'Initial Consultation Task Email', response, body=message)
        return False

def create_ghl_contact(order):
    client = order.client_record
    fields_to_update = {
        "EJxTcGwZCV65s7xGtCSH": order.status,
        "HHoaP63rpNHCFUY6S52X": order.order_date.strftime("%m/%d/%Y"),
        "pIkU6BFYLPhccGXGkP5h": order.tracking_number,
        "4Zn8WaFPeawmQDupjgr7": order.medication,
        "lIdetCTaIPdwwVUfEqM3": order.vial_size,
        "j2iguKKYpFhdtYduYIxZ": order.initial_dose,
        # "kzafepluO59zKHgopsP2": "5mg/mL"  # Concentration
    }
    url = "https://services.leadconnectorhq.com/contacts/"
    custom_fields = [{"id": field_id, "field_value": field_value} for field_id, field_value in fields_to_update.items()]
    data = {
        "firstName": client.first_name,
        "lastName": client.last_name,
        "name": f"{client.first_name} {client.last_name}",
        "email": client.email,
        "phone": client.mobile_phone,
        "customFields": custom_fields,
        "locationId": location_id,
    }
    response = requests.post(url, headers=headers(), json=data)
    if response.status_code == 201:
        contact = response.json()
        client.go_high_level_id = contact.get('contact', '').get('id', '')
        db.session.commit()
        print("Created ghl contact successfully.")
        return client.go_high_level_id
    else:
        return False

def update_ghl_tags(contact_id, tag_names, action):
    if isinstance(tag_names, str):
        tags = [tag_names]
    elif isinstance(tag_names, (list, tuple)):
        tags = tag_names
    else:
        raise TypeError("tag_id must be a string or an array of strings")
    if not contact_id:
        return "GHL contact IS is not found!"
    contact_id = get_ghl_id_as_per_env(contact_id)
    url = f"https://services.leadconnectorhq.com/contacts/{contact_id}/tags"
    payload = json.dumps({"tags": tags})
    if action:
        response = requests.request("POST", url, headers=headers(), data=payload)
    else:
        response = requests.request("DELETE", url, headers=headers(), data=payload)
    if response.status_code == 201:
        print(response.text)

def update_customer_tags(contact_id, tag, order_id):
    order = Order.query.get(order_id)

    if not contact_id:
        return "GHL contact IS is not found!"

    contact_id = get_ghl_id_as_per_env(contact_id)
    update_contact_custom_fields(contact_id, order, None, None)
    url = f"https://services.leadconnectorhq.com/contacts/{contact_id}/tags"
    payload = json.dumps({"tags": [tag]})
    response = requests.request("POST", url, headers=headers(), data=payload)
    if response.status_code == 201:
        print(response.text)

def update_selected_contact_custom_fields(client_record_id, data):
    client = ClientRecord.query.get(client_record_id)
    if not client:
        return "ClientRecord is not found."

    contact_id = get_ghl_id_as_per_env(client.go_high_level_id)
    fields_to_update = {
        "EJxTcGwZCV65s7xGtCSH": data.get("status", ""),
        "HHoaP63rpNHCFUY6S52X": data.get("order_date", ""),
        "pIkU6BFYLPhccGXGkP5h": data.get("tracking_number", ""),
        "4Zn8WaFPeawmQDupjgr7": data.get("medication", ""),
        "lIdetCTaIPdwwVUfEqM3": data.get("vial_size", ""),
        "j2iguKKYpFhdtYduYIxZ": data.get("initial_dose", ""),
        "kzafepluO59zKHgopsP2": data.get("concentration", ""),
    }
    url = f"https://services.leadconnectorhq.com/contacts/{contact_id}"
    custom_fields = [{"id": field_id, "field_value": field_value} for field_id, field_value in fields_to_update.items()]
    data = {
        "firstName": client.first_name,
        "lastName": client.last_name,
        "name": f"{client.first_name} {client.last_name}",
        "customFields": custom_fields
    }
    response = requests.put(url, headers=headers(), json=data)
    if response.status_code == 200:
        return response.json()
    else:
        return {
            'error': f"Failed to update contact. Status code: {response.status_code}",
            'details': response.text
        }

def update_contact_custom_fields(contact_id, order=None, next_session_date=None, vf_form_id=None):
    client = ClientRecord.query.filter_by(go_high_level_id=contact_id).first()
    if order:
        fields_to_update = {
            "EJxTcGwZCV65s7xGtCSH": order.status,
            "HHoaP63rpNHCFUY6S52X": order.order_date.strftime("%m/%d/%Y"),
            "pIkU6BFYLPhccGXGkP5h": order.tracking_number,
            "4Zn8WaFPeawmQDupjgr7": order.medication,
            "lIdetCTaIPdwwVUfEqM3": order.vial_size,
            "j2iguKKYpFhdtYduYIxZ": order.initial_dose,
            # "kzafepluO59zKHgopsP2": "5mg/mL"  # Concentration
        }
    elif next_session_date:
        fields_to_update = {
            "05kSlzVhoj6KDKzxAIsh": next_session_date
        }
    elif vf_form_id:
        fields_to_update = {
            "J3ywbkzw5BYlZNdThfjh": vf_form_id
        }

    url = f"https://services.leadconnectorhq.com/contacts/{contact_id}"
    custom_fields = [{"id": field_id, "field_value": field_value} for field_id, field_value in fields_to_update.items()]
    data = {
        "firstName": client.first_name,
        "lastName": client.last_name,
        "name": f"{client.first_name} {client.last_name}",
        "customFields": custom_fields
    }
    response = requests.put(url, headers=headers(), json=data)

    if response.status_code == 200:
        return response.json()
    else:
        return {
            'error': f"Failed to update contact. Status code: {response.status_code}",
            'details': response.text
        }

def create_email_content(client_data, form_data):
    email_template = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>New Initial Consultation Form Created</title>
    </head>
    <body>
        <p>Dear Support Team,</p>

        <p>An initial consultation form has been created for a client. Below are the details:</p>

        <h3>Client Information:</h3>
        <ul>
            <li><strong>Name:</strong> {client_data.get('first_name', 'N/A')} {client_data.get('last_name', 'N/A')}</li>
            <li><strong>Email:</strong> {client_data.get('email', 'N/A')}</li>
            <li><strong>Mobile Phone:</strong> {client_data.get('mobile_phone', 'N/A')}</li>
            <li><strong>Age:</strong> {client_data.get('age', 'N/A')}</li>
            <li><strong>Status:</strong> {client_data.get('status', 'N/A')}</li>
            <li><strong>Date Created:</strong> {client_data.get('date_created', 'N/A')}</li>
        </ul>

        <h3>Form Information:</h3>
        <ul>
            <li><strong>Form ID:</strong> {form_data.get('form_id', 'N/A')}</li>
            <li><strong>Form Name:</strong> Initial Consultation</li>
            <li><strong>Created At:</strong> {form_data.get('created_at', 'N/A')}</li>
            <li><strong>Status:</strong> {form_data.get('status', 'N/A')}</li>
            <li><strong>Link to Form:</strong> <a href="{form_data.get('form_pb_link', 'N/A')}">{form_data.get('form_pb_link', 'N/A')}</a></li>
        </ul>

        <h3>Task Information:</h3>
        <ul>
            <li><strong>Task Message:</strong> {form_data.get('task_message', 'N/A')}</li>
        </ul>

        <p>Please take the necessary actions.</p>

        <p>Best Regards,<br>Your System</p>
    </body>
    </html>
    """
    return email_template.strip()

def plan_change_email_and_medication_switch(virtual_follow_up_id):
    virtual_follow_up = VirtualFollowUp.query.get(virtual_follow_up_id)
    client_record_id = virtual_follow_up.client_record_id

    if virtual_follow_up.new_plan:
        message = plan_change(virtual_follow_up)
        subject = "Patient Requested to change plan"
        send_email_to_support_for_plan_and_medcacation(message, subject, client_record_id)

    if virtual_follow_up.new_medication and (virtual_follow_up.new_medication not in ["Semaglutide", "Tirzepatide"]):
        message = medication_change_template(virtual_follow_up)
        subject = "Patient is insurance and needs refill"
        send_email_to_support_for_plan_and_medcacation(message, subject, client_record_id)

def send_email_to_support_for_plan_and_medcacation(message, subject, client_record_id):
    url = "https://services.leadconnectorhq.com/conversations/messages"
    payload = json.dumps({
        "type": "Email",
        "contactId": support_contact_id,
        "subject" : subject,
        "html": message,

    })
    response = requests.request("POST", url, headers=headers(), data=payload)
    if response.status_code == 201:
        response = json.loads(response.text)
        create_email_log(client_record_id, response.get('messageId', 'N/A'), 'Sent', subject, response, body=message)
    else:
        response = json.loads(response.text)
        create_email_log(client_record_id, response.get('messageId', 'N/A'), 'Failed', subject, response, body=message)
        return False

def plan_change(virtual_follow_up):
    from app.services import dose_adjustment
    message = dose_adjustment(virtual_follow_up)
    ghl_id = virtual_follow_up.client_record.go_high_level_id if virtual_follow_up.client_record.go_high_level_id else ''
    form_link = f"https://my.practicebetter.io/#/p/clients/{virtual_follow_up.client_record_id}" if virtual_follow_up.client_record_id else "Unavailable"
    ghl_link = f"https://app.gohighlevel.com/v2/location/{location_id}/contacts/detail/{ghl_id}" if ghl_id else "Unavailable"
    goals = virtual_follow_up.new_goals if virtual_follow_up.new_goals else ''
    email_template = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Requesting to Update Plan, Meditation, and Dose</title>
    </head>
    <body>
        <p>Dear Support Team,</p>
        <p>After reviewed current plan and updates plan, meditation and dosage to better align with your needs.</p>
        <h3>Updated Plan and Doses:</h3>
        <ul>
            <li><strong>Name:</strong> {virtual_follow_up.client_record.first_name} {virtual_follow_up.client_record.last_name}</li>
            <li><strong>Email:</strong> {virtual_follow_up.client_record.email}</li>
        </ul>
        <h3>Updated Plan and Doses:</h3>
        <ul>
            <li><strong>Current Plan:</strong> {virtual_follow_up.plan_name}</li>
            <li><strong>New Plan Requested:</strong> {virtual_follow_up.new_plan} {goals}</li>
            {message}

            <li><strong>Link To Practice Better Profile:</strong> <a href="{form_link}">{'Practice Better Link' if form_link != 'Unavailable' else 'Unavailable'}</a></li>
           <li><strong>Link TO Go-High-level Profile:</strong> <a href="{ghl_link}">{'Practice Better Link' if ghl_link != 'Unavailable' else 'Unavailable'}</a></li>

        </ul>
        <p>Please review these updates and let us know if you have any questions or require further assistance.</p>
        <p>Best Regards,<br>Your System</p>
    </body>
    </html>
    """
    return email_template.strip()

def medication_change_template(virtual_follow_up):
    from app.services import dose_adjustment
    ghl_id = virtual_follow_up.client_record.go_high_level_id if virtual_follow_up.client_record.go_high_level_id else ''
    message = dose_adjustment(virtual_follow_up)

    form_link = f"https://my.practicebetter.io/#/p/clients/{virtual_follow_up.client_record_id}" if virtual_follow_up.client_record_id else "Unavailable"
    ghl_link = f"https://app.gohighlevel.com/v2/location/{location_id}/contacts/detail/{ghl_id}" if ghl_id else "Unavailable"

    email_template = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Insurance and Refill Request</title>
    </head>
    <body>
        <p>Dear Support Team,</p>
        <p>We noticed that your current prescription is nearing completion, and it’s time to arrange a refill. </p>
        <h3>Refill Details:</h3>
        <ul>
            <li><strong>Name:</strong> {virtual_follow_up.client_record.first_name} {virtual_follow_up.client_record.last_name}</li>
            <li><strong>Email:</strong> {virtual_follow_up.client_record.email}</li>
            {message}
           <li><strong>Link To Practice Better Profile:</strong> <a href="{form_link}">{'Practice Better Link' if form_link != 'Unavailable' else 'Unavailable'}</a></li>
           <li><strong>Link TO Go-High-level Profile:</strong> <a href="{ghl_link}">{'Practice Better Link' if ghl_link != 'Unavailable' else 'Unavailable'}</a></li>
      </ul>
        <p>Best Regards,<br>Your System</p>
    </body>
    </html>
    """
    return email_template.strip()
