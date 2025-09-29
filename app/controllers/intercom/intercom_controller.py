import logging
from flask import Blueprint, jsonify, request
from app.models import CheckIn, ClientRecord
from app.database import db
from sqlalchemy import exc
from datetime import datetime
from app.helpers.error_handler_helper import pydantic_validattion_handler
from pydantic import ValidationError
import bcrypt
from sqlalchemy.exc import SQLAlchemyError
from app.models import  ClientRecord
from app.helpers.login_helper import api_key_required
from app.helpers.users_helper import find_user
from app.helpers.api_log_helper import create_api_log, update_api_log
from app.services import *

intercom_data_connecters_routes = Blueprint('intercom_data_connecters_routes', __name__)
logger = logging.getLogger(__name__)

@intercom_data_connecters_routes.before_request
def log_request_info():
    print(f"Request Received: {request.method} {request.path} at {datetime.utcnow()}")
    print(f"Request Headers: {request.headers}")
    print(f"Request Body: {request.get_data()}")

    if request.method in ['PUT', 'POST']:
        create_api_log(request)

@intercom_data_connecters_routes.after_request
def log_response_info(response):
    status = response.status_code
    response_data = response.get_data()
    print(f"Response Status: {status}")
    print(f"Response Data: {response_data}")

    if request.method in ['PUT', 'POST']:
        update_api_log(status, response_data)

    return response

@intercom_data_connecters_routes.route('/check-email/<email>/<contact_id>', methods=['GET'])
@api_key_required
def check_user_existence(email, contact_id):
    client_record = ClientRecord.query.filter_by(email=email).first()
    if client_record and client_record.mobile_phone:
        phone_number = add_country_code(client_record)
        send_otp_to_customer(phone_number)
        return jsonify({
            "exists": True,
            "client_id": client_record.id,
            "email": client_record.email
        }), 200
    else:
        return jsonify({
            "exists": False,
            "message": "No client found with this email"
        }), 404

@intercom_data_connecters_routes.route('/verify_otp/<email>/<OTP>/<contact_id>', methods=['GET'])
@api_key_required
def verify_otp(email, OTP, contact_id):
    try:
        client_record = ClientRecord.query.filter_by(email=email).first()
        if not client_record:
            return jsonify({
                "exists": False,
                "verified": False,
                "message": "No client found with this email"
            }), 404

        phone_number = add_country_code(client_record)
        if validate_otp(OTP) and verify_customer_otp(phone_number, OTP):
            client_record.intercom_id = contact_id
            db.session.commit()
            return jsonify({
                "verified": True,
                "PB ID": client_record.id,
                "Email": client_record.email,
                "Phone": phone_number,
            }), 200
        else:
            return jsonify({
                "exists": True,
                "verified": False,
                "message": "OTP verification failed"
            }), 400

    except Exception as e:
        return jsonify({
            "exists": False,
            "verified": False,
            "message": f"Server error: {str(e)}"
        }), 500