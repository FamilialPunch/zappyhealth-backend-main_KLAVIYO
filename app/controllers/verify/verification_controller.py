import os
import logging
from app.database import db
from datetime import datetime
from app.helpers.api_log_helper import create_api_log, update_api_log
from flask import Blueprint, jsonify, request, redirect
from app.models import ClientRecord
from app.services.stripe_service import StripeVerificationService

verification_routes = Blueprint('verification_routes', __name__)
logger = logging.getLogger(__name__)

@verification_routes.before_request
def log_request_info():
    print(f"Request Received: {request.method} {request.path} at {datetime.utcnow()}")
    print(f"Request Headers: {request.headers}")
    print(f"Request Body: {request.get_data()}")

    if request.method in ['PUT', 'POST']:
        create_api_log(request)

@verification_routes.after_request
def log_response_info(response):
    status = response.status_code
    response_data = response.get_data()
    print(f"Response Status: {status}")
    print(f"Response Data: {response_data}")

    if request.method in ['PUT', 'POST']:
        update_api_log(status, response_data)

    return response

@verification_routes.route('/initiate/<client_record_id>', methods=['GET'])
def intake_forms(client_record_id):
    client_record = ClientRecord.query.get(client_record_id)
    if not client_record:
        return redirect("https://zappyhealth.com?msg=patient_not_found")

    stripe_service = StripeVerificationService(client_record.id)
    response = stripe_service.create_verification_session()
    return redirect(response.get('url'))