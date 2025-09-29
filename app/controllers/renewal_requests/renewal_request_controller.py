import logging
from flask import Blueprint, jsonify, request
from app.models import RenewalRequest, Pharmacy, Package
from app.database import db
from sqlalchemy import exc, any_
from datetime import datetime
from app.helpers.error_handler_helper import pydantic_validattion_handler
from pydantic import ValidationError
import bcrypt
from sqlalchemy.exc import SQLAlchemyError

from app.helpers.login_helper import api_key_required
from app.helpers.users_helper import find_user
from app.helpers.api_log_helper import create_api_log, update_api_log

renewal_request_routes = Blueprint('renewal_request_routes', __name__)
logger = logging.getLogger(__name__)

@renewal_request_routes.before_request
def log_request_info():
    print(f"Request Received: {request.method} {request.path} at {datetime.utcnow()}")
    print(f"Request Headers: {request.headers}")
    print(f"Request Body: {request.get_data()}")

    if request.method in ['PUT', 'POST']:
        create_api_log(request)

@renewal_request_routes.after_request
def log_response_info(response):
    status = response.status_code
    response_data = response.get_data()
    print(f"Response Status: {status}")
    print(f"Response Data: {response_data}")

    if request.method in ['PUT', 'POST']:
        update_api_log(status, response_data)

    return response

@renewal_request_routes.route('/renewal-request/<uuid:request_id>', methods=['GET'])
def get_renewal_request(request_id):
    print(request_id)
    renewal_request = RenewalRequest.query.get(request_id)
    if renewal_request:
        client_record = renewal_request.client_record
        profile = client_record.profile if client_record.profile else {}
        state_code = profile.get("address", {}).get("region") if "address" in profile else ""
        packages = Package.query.join(Pharmacy).filter("DC" == any_(Pharmacy.states), Package.service_type == "Weight Loss").order_by(Package.medication).all()
        # packages = Package.query.join(Pharmacy).filter("DC" == any_(Pharmacy.states), Package.service_type == "Peptides").order_by(Package.medication).all()
        packages_json = [package.to_dict() for package in packages]
        print(packages_json)
        return jsonify({"message": "Request loadded successfully.", "packages": packages_json, "client_record": client_record.to_dict()}), 200
    else:
        return jsonify({"message": "Request Not Found."}), 404