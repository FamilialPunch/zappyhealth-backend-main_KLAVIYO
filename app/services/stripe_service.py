import os
import requests
from datetime import datetime
from app.database import db
from dotenv import load_dotenv

from app.models.client_record import ClientRecord

load_dotenv()

class StripeVerificationService:
    def __init__(self, client_record_id):
        self.client_record_id = client_record_id
        self.api_key = os.getenv('STRIPE_API_KEY')
        self.base_url = 'https://api.stripe.com/v1'

    def create_verification_session(self):
        url = f"{self.base_url}/identity/verification_sessions"

        headers = {
            'Content-Type': 'application/x-www-form-urlencoded',
            'Authorization': f'Bearer {self.api_key}'
        }

        data = {
            'type': 'document',
            'metadata[user_id]': self.client_record_id,
            'client_reference_id': self.client_record_id,
            'return_url': 'https://zappyhealth.com'
        }

        response = requests.post(url, headers=headers, data=data)
        result = response.json()
        try:
            self.save_verification_session(
                stripe_id = result.get('id'),
                client_secret=result.get('client_secret')
            )
        except Exception as e:
            print(f"Error saving verification session: {str(e)}")

        return result

    def save_verification_session(self, stripe_id, client_secret):
        try:
            client_record = ClientRecord.query.get(self.client_record_id)
            client_record.stripe_id = stripe_id
            client_record.stripe_client_secret = client_secret
            db.session.commit()
        except Exception as e:
            print(f"Error saving verification session: {str(e)}")
