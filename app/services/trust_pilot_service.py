import os
import requests
import json
import base64
import logging
from dotenv import load_dotenv

from app.database import db
from app.models import ClientRecord

load_dotenv()
TP_ClientId = os.environ.get('TRUSTPILOT_CLIENT_ID')
TP_ClientSecret = os.environ.get('TRUSTPILOT_CLIENT_SECRET')
business_unit_id = os.environ.get('TRUSTPILOT_BUSINESS_UNIT_ID')
x_business_user_id = os.environ.get('X_BUSINESS_USER_ID')

trustpilot_auth_url = "https://api.trustpilot.com/v1/oauth/oauth-business-users-for-applications/accesstoken"
trustpilot_session_review_invitation_link_url = f"https://invitations-api.trustpilot.com/v1/private/business-units/{business_unit_id}/invitation-links"
trustpilot_create_invitation_url = f"https://invitations-api.trustpilot.com/v1/private/business-units/{business_unit_id}/invitations"

def generate_auth_token():
    try:
        basic_auth = f"{TP_ClientId}:{TP_ClientSecret}"
        encoded_auth = base64.b64encode(basic_auth.encode()).decode()
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded',
            'Authorization': f'Basic {encoded_auth}'
        }
        payload = {'grant_type': 'client_credentials'}
        response = requests.post(trustpilot_auth_url, headers=headers, data=payload)
        response.raise_for_status()
        json_response = response.json()
        trustpilot_access_token = json_response.get('access_token')
        return trustpilot_access_token
    except Exception as e:
        logging.error(f'Error authenticating with Trustpilot: {e}')
        return f'Error authenticating with Trustpilot: {e}'

def create_email_invitation(first_name, email):
    trustpilot_access_token = generate_auth_token()

    try:
        raw_data_create_invitation = {
            "replyTo": "solutions@zappyhealth.com",
            "locale": "en-US",
            "senderName": "Zappy Health",
            "senderEmail": "noreply.invitations@trustpilotmail.com",
            "locationId": "",
            "referenceNumber": "",
            "recipientName": first_name,
            "recipientEmail": email,
            "type": "email",
            "serviceReviewInvitation": {
                "templateId": "529c0abfefb96008b894ad02",
                "redirectUri": "https://zappyhealth.com"
            }
        }
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {trustpilot_access_token}',
            'x-business-user-id': x_business_user_id
        }
        response = requests.post(trustpilot_create_invitation_url, headers=headers, json=raw_data_create_invitation)
        response.raise_for_status()
        logging.info('Invitation created successfully.')
        return response.json()
    except Exception as e:
        logging.error(f'Error creating Trustpilot invitation: {e}')
        return f'Error authenticating with Trustpilot: {e}'

def generate_review_link(patient_email, first_name):
    trustpilot_access_token = generate_auth_token()
    try:
        raw_data = {
            "locationId": "123",
            "email": patient_email,
            "name": first_name,
            "locale": "en-US",
            "redirectUri": "https://zappyhealth.com"
        }
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {trustpilot_access_token}'
        }
        response = requests.post(trustpilot_session_review_invitation_link_url, headers=headers, json=raw_data)
        response.raise_for_status()
        json_response = response.json()
        service_review_id = json_response.get('id')
        service_review_url = json_response.get('url')
        logging.info(f'Service Review ID: {service_review_id}, URL: {service_review_url}')
        return service_review_url
    except Exception as e:
        logging.error(f'Error creating Trustpilot session review invitation link: {e}')
        return f'Error creating Trustpilot session review invitation link: {e}'