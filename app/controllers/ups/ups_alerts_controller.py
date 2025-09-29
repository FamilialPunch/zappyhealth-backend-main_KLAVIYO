import logging
from datetime import datetime
from app.models import Order
from app.database import db
from app.helpers.api_log_helper import create_api_log, update_api_log
from flask import Blueprint, jsonify, request

ups_tracking_routes = Blueprint('ups_tracking_routes', __name__)
logger = logging.getLogger(__name__)

@ups_tracking_routes.before_request
def log_request_info():
    print(f"Request Received: {request.method} {request.path} at {datetime.utcnow()}")
    print(f"Request Headers: {request.headers}")
    print(f"Request Body: {request.get_data()}")

    if request.method in ['POST']:
        create_api_log(request)

@ups_tracking_routes.after_request
def log_response_info(response):
    status = response.status_code
    response_data = response.get_data()
    print(f"Response Status: {status}")
    print(f"Response Data: {response_data}")

    if request.method in ['POST']:
        update_api_log(status, response_data)

    return response

@ups_tracking_routes.route('/ups_tracking_alert', methods=['POST'])
def ups_alerts():
	data = request.get_json()
	tracking_number = data.get('trackingNumber')
	if tracking_number:
		order = Order.query.filter(Order.parent_order_id.is_(None)).filter_by(tracking_number=tracking_number).first()
		if order:
			status = data.get('activityStatus', {}).get('description')
			order.ups_status = status
			db.session.commit()
			print(f"Order marked succesfully with status --> {status}")
	return jsonify({"message": "Event recieved succesfully"}), 200
