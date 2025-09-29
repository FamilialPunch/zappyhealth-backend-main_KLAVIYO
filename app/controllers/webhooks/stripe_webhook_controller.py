import os
from httpx import Client
import logging, stripe
from datetime import datetime
from dotenv import load_dotenv
from app.database import db
from app.helpers.api_log_helper import create_api_log, update_api_log
from flask import Blueprint, jsonify, request
from app.models import ClientRecord
from app.workers.jobs.practice_better_job import update_client_tag
from app.workers.client_record_worker import update_ghl_customer_tag_job
load_dotenv()

stripe_webhook_routes = Blueprint('stripe_webhook_routes', __name__)
logger = logging.getLogger(__name__)

@stripe_webhook_routes.before_request
def log_request_info():
    print(f"Request Received: {request.method} {request.path} at {datetime.utcnow()}")
    print(f"Request Headers: {request.headers}")
    print(f"Request Body: {request.get_data()}")

    if request.method in ['PUT', 'POST']:
        create_api_log(request)

@stripe_webhook_routes.after_request
def log_response_info(response):
    status = response.status_code
    response_data = response.get_data()
    print(f"Response Status: {status}")
    print(f"Response Data: {response_data}")

    if request.method in ['PUT', 'POST']:
        update_api_log(status, response_data)

    return response

@stripe_webhook_routes.route('/stripe-verification', methods=['POST'])
def handle_verification_webhook():
    payload = request.data
    sig_header = request.headers.get('Stripe-Signature')
    webhook_secret = os.getenv('STRIPE_WEBHOOK_SECRET')  # Get from environment variable

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, webhook_secret)
    except ValueError as e:
        return jsonify({'error': 'Invalid payload'}), 400
    except stripe.error.SignatureVerificationError as e:
        return jsonify({'error': 'Invalid signature'}), 400

    if event['type'] == 'identity.verification_session.verified':
        verification_session = event['data']['object']
        user_id = verification_session.get('client_reference_id')
        # session_id = verification_session.get('id')

        if not user_id:
            return jsonify({
                'status': 'error',
                'message': 'No user_id found in verification session metadata'
            }), 400

        try:
            success = update_user_verification_status(user_id)
            if success:
                return jsonify({
                    'status': 'success',
                    'message': f'User {user_id} has been verified'
                }), 200
            else:
                return jsonify({
                    'status': 'error',
                    'message': f'Failed to update verification status for user {user_id}'
                }), 500
        except Exception as e:
            return jsonify({
                'status': 'error',
                'message': f'Error processing verification: {str(e)}'
            }), 500

    elif event['type'] == 'identity.verification_session.requires_input':
        pass
    elif event['type'] == 'identity.verification_session.canceled':
        pass
    return jsonify({'status': 'received'}), 200

def update_user_verification_status(user_id):
    try:
        client_record = ClientRecord.query.filter_by(id=user_id).first()
        if client_record:
            client_record.stripe_verification = True
            client_record.id_verification_reminder_sent_at = None
            client_record.marked_verified_at = datetime.utcnow()
            db.session.commit()

            ### Add 'Verified' tag --> PB
            update_client_tag.apply_async(args=[client_record.id, "67ce8d3a174c3b568a9577f1"])
            ### Add 'Verified' tag --> GHL
            update_ghl_customer_tag_job.apply_async(args=[client_record.id, "Verified", True])

            ### Remove 'New-lead' and 'Not Verified' tags --> PB
            update_client_tag.apply_async(args=[client_record.id, ["66bb973fe8a536d9708775c1", "67ce8b13174c3b568a92b80c"], "remove"])
            ### Remove 'New-lead' and 'Not Verified' tags --> GHL
            update_ghl_customer_tag_job.apply_async(args=[client_record.id, ["New Lead", "Not Verified"], False])
            return True
        else:
            return False
    except Exception as e:
        print(f"Error updating user verification status: {str(e)}")
        return False
