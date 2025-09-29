import os
import json
import http.client
import logging
import requests
from dotenv import load_dotenv
from app.services import send_otp_to_customer

load_dotenv()
CRISP_API_TOKEN = os.getenv("CRISP_API_TOKEN")
HOME_DIR = os.getenv("HOME_DIR")
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

HEADERS = {
      'Content-Type': 'application/json',
      'X-Crisp-Tier': 'plugin',
      'Authorization': f"Basic {CRISP_API_TOKEN}"
    }

def update_guest_visitor_details(website_id, session_id, email):
    url = f"https://api.crisp.chat/v1/website/{website_id}/conversation/{session_id}/meta"
    payload = json.dumps({
      "email": email
    })
    response = requests.request("PATCH", url, headers=HEADERS, data=payload)

def update_practice_better_link(website_id, session_id, client_id):
    url = f"https://api.crisp.chat/v1/website/{website_id}/conversation/{session_id}/meta"
    payload = json.dumps({
      "data": {
        "Practice_Better_Profile": f"https://my.practicebetter.io/#/p/clients/{client_id}",
        "Admin_Profile": f"https://admin.zappyhealth.com/customers/{client_id}",
        "Session_Status": "VERIFIED"
      }
    })
    response = requests.request("PATCH", url, headers=HEADERS, data=payload)

def update_visitor_details(website_id, session_id, name, email, phone_number):
    url = f"https://api.crisp.chat/v1/website/{website_id}/conversation/{session_id}/meta"
    payload = json.dumps({
      "nickname": name,
      "email": email,
      "phone": phone_number
    })
    response = requests.request("PATCH", url, headers=HEADERS, data=payload)

def send_prompt_and_otp_to_user(website_id, session_id, phone_number, send_otp = True, message = None):
    if send_otp:
      status = send_otp_to_customer(phone_number)
      if status:
        message = "Please enter the verification code we texted you"
      else:
        message = "It looks like there is an issue with your login. You can still proceed as a guest user and ask your questions. I'm here to help!"
        send_message(website_id, session_id, message)
        return False

    url = f"https://api.crisp.chat/v1/website/{website_id}/conversation/{session_id}/message"
    payload = json.dumps({
      "type": "field",
      "from": "operator",
      "origin": "chat",
      "content": {
        "id": "enter-otp",
        "text": message,
        "explain": "123456",
        "required": True
      },
      "user": 
          {
            "type": "website",
            "nickname": "ZAPPY"
          }
    })
    response = requests.request("POST", url, headers=HEADERS, data=payload)

def send_message(website_id, session_id, reply):
    print(reply)
    url = f"https://api.crisp.chat/v1/website/{website_id}/conversation/{session_id}/message"
    payload = json.dumps({
      "type": "text",
      "from": "operator",
      "origin": "chat",
      "content": reply,
      "user": 
	      {
	      	"type": "website",
	      	"nickname": "ZAPPY"
	      }
    })
    response = requests.request("POST", url, headers=HEADERS, data=payload)
    return reply

def send_email_prompt(website_id, session_id):
    url = f"https://api.crisp.chat/v1/website/{website_id}/conversation/{session_id}/message"
    payload = json.dumps({
      "type": "field",
      "from": "operator",
      "origin": "chat",
      "content": {
        "id": "enter-email",
        "text": f"Please provide the registered email address with ZappyHealth",
        "explain": "john-doe@gmail.com",
        "required": True
      },
      "user": 
          {
            "type": "website",
            "nickname": "ZAPPY"
          }
    })
    response = requests.request("POST", url, headers=HEADERS, data=payload)

def get_operator(operator):
    return operator['user_id'] if operator else None

def get_conversations(page_number):
    conn = http.client.HTTPSConnection("api.crisp.chat")
    # conn.request("GET", f"/v1/website/16b71005-4480-4661-8e72-ca70cec079eb/conversations/{page_number}?per_page=50&filter_date_start=2024-11-20T12:00:00.000Z&filter_date_end=2025-05-20T23:59:00.000Z", '', HEADERS)
    conn.request("GET", f"/v1/website/16b71005-4480-4661-8e72-ca70cec079eb/conversations/{page_number}?per_page=50", '', HEADERS)
    res = conn.getresponse()
    data = res.read().decode("utf-8")
    return json.loads(data)

def conversation_messages(session_id):
    conn = http.client.HTTPSConnection("api.crisp.chat")
    conn.request("GET", f"/v1/website/16b71005-4480-4661-8e72-ca70cec079eb/conversation/{session_id}/messages", '', HEADERS)
    res = conn.getresponse()
    data = res.read().decode("utf-8")
    if data:
      return json.loads(data)
    else:
      return {}

def people_profile(people_id):
    conn = http.client.HTTPSConnection("api.crisp.chat")
    conn.request("GET", f"/v1/website/16b71005-4480-4661-8e72-ca70cec079eb/people/profile/{people_id}", '', HEADERS)
    res = conn.getresponse()
    data = res.read().decode("utf-8")
    return json.loads(data)

def check_assignee(session_id):
    conn = http.client.HTTPSConnection("api.crisp.chat")
    conn.request("GET", f"/v1/website/16b71005-4480-4661-8e72-ca70cec079eb/conversation/{session_id}/routing", '', HEADERS)
    res = conn.getresponse()
    data = res.read().decode("utf-8")
    print(f"Session assigned to --> {data}")
    data = json.loads(data)
    if data.get('data', None).get('assigned', None):
      return False
    else:
      return True

def assigned_session_to_bot(session_id):
    conn = http.client.HTTPSConnection("api.crisp.chat")
    payload = json.dumps({
      "assigned": None
    })
    conn.request("PATCH", f"/v1/website/16b71005-4480-4661-8e72-ca70cec079eb/conversation/{session_id}/routing", payload, HEADERS)
    res = conn.getresponse()
    data = res.read().decode("utf-8")
    print(f"Assigned to BOT --> {data}")
    return json.loads(data)