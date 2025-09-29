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

from app.helpers.login_helper import api_key_required
from app.helpers.users_helper import find_user
from app.helpers.api_log_helper import create_api_log, update_api_log
from app.schemas import CheckInSchema

check_in_automation_routes = Blueprint('check_in_automation_routes', __name__)
logger = logging.getLogger(__name__)

@check_in_automation_routes.before_request
def log_request_info():
    print(f"Request Received: {request.method} {request.path} at {datetime.utcnow()}")
    print(f"Request Headers: {request.headers}")
    print(f"Request Body: {request.get_data()}")

    if request.method in ['PUT', 'POST']:
        create_api_log(request)

@check_in_automation_routes.after_request
def log_response_info(response):
    status = response.status_code
    response_data = response.get_data()
    print(f"Response Status: {status}")
    print(f"Response Data: {response_data}")

    if request.method in ['PUT', 'POST']:
        update_api_log(status, response_data)

    return response

@check_in_automation_routes.route('/check-ins/<uuid:check_in_id>', methods=['GET'])
@api_key_required
def get_check_in(check_in_id):
    try:
        check_in = CheckIn.query.get(check_in_id)

        if check_in:
            return jsonify(check_in.to_dict()), 200
        else:
            return jsonify({"error": "Check-In record not found."}), 404
    except Exception as e:
        return jsonify({"error": f"An unexpected error occurred {str(e)}"}), 500


@check_in_automation_routes.route('/check-ins', methods=['POST'])
@api_key_required
def create_check_in():
    data = request.get_json()
    email = data.get('email', '')
    if not email:
        return jsonify({"error": "Email is required!"}), 404

    client = ClientRecord.query.filter_by(email=email).first()
    if not client:
        return jsonify({"error": "Client Record not found"}), 404

    if not data:
        return jsonify({"error": "Body payload is missing"}), 404

    try:
        check_in_data = CheckInSchema(**data, client_record_id=client.id)

        check_in = CheckIn(
            client_record_id=client.id,
            date=check_in_data.date,
            weight=check_in_data.weight,
            satisfaction=check_in_data.satisfaction,
            medication=check_in_data.medication,
            last_vial_used=check_in_data.last_vial_used
        )
        db.session.add(check_in)
        db.session.commit()
        return jsonify({"message": "Check-in created successfully", "check_in": check_in.to_dict()}), 201

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

    except ValidationError as ve:
        return pydantic_validattion_handler(ve)

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {str(e)}"}), 500

@check_in_automation_routes.route('/check-ins/<uuid:check_in_id>', methods=['PUT'])
@api_key_required
def update_check_in(check_in_id):
    data = request.get_json()
    try:
        check_in = CheckIn.query.get(check_in_id)

        if check_in:
            if 'date' in data:
                check_in.date = datetime.strptime(data.get('date'), '%m/%d/%Y')
            if 'weight' in data:
                check_in.weight = data.get('weight')
            if 'satisfaction' in data:
                check_in.satisfaction = data.get('satisfaction')
            if 'medication' in data:
                check_in.medication = data.get('medication')
            if 'last_vial_used' in data:
                check_in.last_vial_used = data.get('last_vial_used')
            if 'adjusted_dose' in data:
                check_in.adjusted_dose = data.get('adjusted_dose')
            if 'adjusted_units' in data:
                check_in.adjusted_units = data.get('adjusted_units')

            db.session.commit()
            return jsonify({"message": "Check-in updated successfully", "check_in": check_in.to_dict()}), 200
        else:
            return jsonify({"error": "Check-In record not found."}), 404
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {str(e)}"}), 500
