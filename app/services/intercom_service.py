import os
import json
import http.client
from dotenv import load_dotenv
from app.models import ClientRecord
from http.client import HTTPResponse

load_dotenv()
INTERCOM_SECRET_TOKEN = os.environ['INTERCOM_APP_SECRET_TOKEN']

def conn_and_headers():
    conn = http.client.HTTPSConnection("api.intercom.io")
    headers = {
      'Intercom-Version': '2.14',
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      'Authorization': f"Bearer {INTERCOM_SECRET_TOKEN}"
    }
    return conn, headers

def update_intercom_contact(contact_id, data):
    conn, headers = conn_and_headers()
    payload = json.dumps(data)
    conn.request("PUT", f"/contacts/{contact_id}", payload, headers)
    res = conn.getresponse()
    if res.code == 200:
        data = res.read()
        print(data.decode("utf-8"))
        return True, "Intercom contact updated successfully."
    else:
        return False, "Something went wrong with intercom."

def add_tag_to_leads(contact_id):
    data = {
        "id": "11276691"
    }
    conn, headers = conn_and_headers()
    payload = json.dumps(data)
    conn.request("POST", f"/contacts/{contact_id}/tags", payload, headers)
    res = conn.getresponse()
    if res.code == 200:
        data = res.read()
        print(data.decode("utf-8"))
        return True, "Intercom contact updated for tag successfully."
    else:
        return False, "Something went wrong with intercom."


def update_conversation(client_record_id, conversation_id):
    client_record = ClientRecord.query.get(client_record_id)
    contact_id = client_record.intercom_id
    data = {
        "title": "New Lead Signed Up on Practice Better",
        "custom_attributes": {
            "_default_description_": "New Lead Signed Up on Practice Better Via ZappyHealth.com"
        }
    }
    payload = json.dumps(data)
    conn, headers = conn_and_headers()
    conn.request("PUT", f"/conversations/{conversation_id}", payload, headers)
    res = conn.getresponse()
    if res.code == 200:
        data = res.read()
        print(data.decode("utf-8"))
        return True, "Intercom conversation updated successfully."
    else:
        data = res.read()
        print(data.decode("utf-8"))
        return False, "Something went wrong with intercom."

def create_conversation(client_record_id):
    client_record = ClientRecord.query.get(client_record_id)
    if not client_record or not client_record.intercom_id:
        return False, None, "Missing Intercom ID for client record"
    contact_id = client_record.intercom_id
    data = {
        "from": {
            "type": "lead",
            "id": contact_id
        },
        "body": f"Hello there, I am new lead {client_record.first_name} {client_record.last_name}.",
        "message_type": "inapp",
        "type": "user_message"
    }
    conn, headers = conn_and_headers()
    payload = json.dumps(data)
    conn.request("POST", "/messages", payload, headers)  # ✅ use /messages for initiating conversation
    res: HTTPResponse = conn.getresponse()
    body = res.read().decode("utf-8")
    if res.status in (200, 201):  # 201 is the usual success code
        try:
            data = json.loads(body)
            print(data)
        except json.JSONDecodeError:
            return False, None, "Invalid JSON response from Intercom"
        return True, data.get("conversation_id"), "Intercom conversation created successfully."
    else:
        return False, None, f"Intercom error {res.status}: {body}"

def get_intercom_contact(client_record):
    query_values = []
    if client_record.intercom_id:
        query_values.append({
            "field": "id",
            "operator": "=",
            "value": client_record.intercom_id
        })
    if client_record.email:
        query_values.append({
            "field": "email",
            "operator": "=",
            "value": client_record.email
        })
    if client_record.id:
        query_values.append({
            "field": "custom_attributes.PB ID",
            "operator": "=",
            "value": client_record.id
        })
    data = {
        "query": {
            "operator": "OR",
            "value": query_values
        },
        "pagination": {
            "per_page": 10
        }
    }
    conn, headers = conn_and_headers()
    payload = json.dumps(data)
    conn.request("POST", "/contacts/search", payload, headers)
    res: HTTPResponse = conn.getresponse()
    body = res.read().decode("utf-8")
    if res.status == 200:
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            return False, "Invalid JSON response from Intercom"
        duplicates = data.get("data", [])
        total_count = data.get("total_count", 0)
        if duplicates:
            print("List Of Duplicate:", duplicates)
            return True, f"Intercom contact(s) found ({total_count}) successfully.", duplicates
        else:
            return False, "No Intercom duplicates found", []
    else:
        return False, f"Intercom error {res.status}: {body}", []

def create_intercom_contact(client_record):
    from app.services.twilio_auth_service import add_country_code
    client_profile = client_record.profile
    address = client_profile.get('address', {})
    data = {
      "email": client_record.email,
      "role": "lead",
      "workspace_id": "xwc4ofej",
      "type": "contact",
      "owner_id": "",
      "phone": add_country_code(client_record),
      "name": f"{client_record.first_name} {client_record.last_name}",
      "custom_attributes": {
        "PB ID": client_record.id
      },
      "location": {
        "type": "location",
        "country": "USA",
        "region": address.get('region', ''),
        "city": address.get('locality', ''),
        "country_code": "US",
        "continent_code": "NA"
      }
    }
    conn, headers = conn_and_headers()
    payload = json.dumps(data)
    conn.request("POST", f"/contacts", payload, headers)
    res = conn.getresponse()
    if res.code == 200:
        data = json.loads(res.read().decode("utf-8"))
        return True, data.get("id", ""), "Intercom contact created successfully."
    else:
        return False, "", "Something went wrong with intercom."