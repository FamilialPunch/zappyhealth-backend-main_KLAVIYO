import os, re
import json
from twilio.rest import Client
from dotenv import load_dotenv
from typing import Optional

load_dotenv()
account_sid = os.environ['TWILIO_ACCOUNT_SID']
auth_token = os.environ['TWILIO_AUTH_TOKEN']
service_sid = os.environ['TWILIO_AUTH_SERVICE_ID']
client = Client(account_sid, auth_token)

def extract_phone(contact: dict) -> Optional[str]:
    for key in ["mobilePhone", "homePhone", "workPhone"]:
        phone = contact.get(key)
        if phone and phone.strip():
            return phone.strip()
    return None

def normalize_phone(phone: str) -> str:
    if not phone:
        return ""
    phone = phone.strip()
    if phone.startswith("+"):
        phone = "+" + re.sub(r"\D", "", phone[1:])
    else:
        phone = re.sub(r"\D", "", phone)
    # Fix case: +11XXXXXXXXXX -> +1XXXXXXXXXX
    if phone.startswith("+11") and len(phone) == 13:
        phone = "+1" + phone[3:]
    return phone

def add_country_code(client_record) -> str:
    email = getattr(client_record, "email", "")
    phone_number = ""
    if getattr(client_record, "profile", None):
        phone_number = extract_phone(client_record.profile) or ""
    if not phone_number and getattr(client_record, "mobile_phone", None):
        phone_number = client_record.mobile_phone.strip()
    if not phone_number:
        return ""
    phone_number = normalize_phone(phone_number)
    if phone_number.startswith("+"):
        return phone_number
    if email == "hayk@zappyhealth.com":
        return f"+3{phone_number}"
    if email == "prince@bluebash.co":
        return f"+91{phone_number}"
    return f"+1{phone_number}" if phone_number else ""

def send_sms(to_number, from_number, message_body):
    try:
        message = client.messages.create(
            body=message_body,
            from_=from_number,
            to=to_number
        )
        return message.sid
    except Exception as e:
        print(f"Failed to send message: {e}")
        return None

def send_otp_to_customer(phone_number):
    try:
        verification = client.verify \
                             .v2 \
                             .services(service_sid) \
                             .verifications \
                             .create(to=phone_number, channel='sms')
        print("OTP sent successfully.")
        return True
    except Exception as e:
        print(f"Error --> {e}")
        return False


def validate_otp(otp):
    pattern = r'^\d{6}$'
    return True if re.match(pattern, otp) else False

def verify_customer_otp(phone_number, otp):
    verification_check = client.verify \
                               .v2 \
                               .services(service_sid) \
                               .verification_checks \
                               .create(to=phone_number, code=otp)
    return verification_check.status

def lookup_phone_number(phone_details):
    phone_number_instance = client.lookups.v2.phone_numbers(phone_number).fetch()
    phone_details = {
        "calling_country_code": phone_number_instance.calling_country_code,
        "country_code": phone_number_instance.country_code,
        "phone_number": phone_number_instance.phone_number,
        "national_format": phone_number_instance.national_format,
        "valid": phone_number_instance.valid,
        "validation_errors": phone_number_instance.validation_errors,
        "caller_name": phone_number_instance.caller_name,
        "sim_swap": phone_number_instance.sim_swap,
        "call_forwarding": phone_number_instance.call_forwarding,
        "line_status": phone_number_instance.line_status,
        "line_type_intelligence": phone_number_instance.line_type_intelligence,
        "identity_match": phone_number_instance.identity_match,
        "reassigned_number": phone_number_instance.reassigned_number,
        "sms_pumping_risk": phone_number_instance.sms_pumping_risk,
        "phone_number_quality_score": phone_number_instance.phone_number_quality_score,
        "pre_fill": phone_number_instance.pre_fill,
        "url": phone_number_instance.url
    }
    print(json.dumps(phone_details, indent=2))
    return phone_details