import logging
from datetime import datetime
from app.database import db
from app.helpers.api_log_helper import create_api_log, update_api_log
from app.helpers.login_helper import api_key_required
from flask import Blueprint, jsonify, request
from app.workers.jobs.practice_better_job import sync_client_form_requests_job
from app.workers.client_record_worker import send_new_sign_email_to_support

zapier_hook_routes = Blueprint('zapier_hook_routes', __name__)
logger = logging.getLogger(__name__)

@zapier_hook_routes.before_request
def log_request_info():
    print(f"Request Received: {request.method} {request.path} at {datetime.utcnow()}")
    print(f"Request Headers: {request.headers}")
    print(f"Request Body: {request.get_data()}")

    if request.method in ['POST']:
        create_api_log(request)

@zapier_hook_routes.after_request
def log_response_info(response):
    status = response.status_code
    response_data = response.get_data()
    print(f"Response Status: {status}")
    print(f"Response Data: {response_data}")

    if request.method in ['POST']:
        update_api_log(status, response_data)

    return response

@zapier_hook_routes.route('/sync-initial-consultation', methods=['POST'])
@api_key_required
def ups_alerts():
    data = request.get_json()
    client_id = data.get('ID')
    print(client_id)
    print(client_id)
    print(client_id)
    sync_client_form_requests_job.apply_async(args=[client_id])
    send_new_sign_email_to_support.apply_async(args=[client_id], countdown=120)
    return jsonify({"message": "Event recieved succesfully"}), 200
