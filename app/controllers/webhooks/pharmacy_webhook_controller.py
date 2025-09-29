import os
import logging
from datetime import datetime
from app.database import db
from app.helpers.api_log_helper import create_api_log, update_api_log
from flask import Blueprint, jsonify, request
from app.models import Order

pharmacy_webhook_routes = Blueprint('pharmacy_webhook_routes', __name__)
logger = logging.getLogger(__name__)

@pharmacy_webhook_routes.before_request
def log_request_info():
    print(f"Request Received: {request.method} {request.path} at {datetime.utcnow()}")
    print(f"Request Headers: {request.headers}")
    print(f"Request Body: {request.get_data()}")

    if request.method in ['PUT', 'POST']:
        create_api_log(request)

@pharmacy_webhook_routes.after_request
def log_response_info(response):
    status = response.status_code
    response_data = response.get_data()
    print(f"Response Status: {status}")
    print(f"Response Data: {response_data}")

    if request.method in ['PUT', 'POST']:
        update_api_log(status, response_data)

    return response

@pharmacy_webhook_routes.route('/pharmacy_tracking_alert', methods=['POST'])
def pharmacy_tracking_alert():
    auth = request.authorization
    if not auth or not (auth.username and auth.password):
        return jsonify({"message": "Missing or invalid credentials"}), 401

    if auth.username != 'zappyhealth' or auth.password != 'zappyhealth@12345':
        return jsonify({"message": "Unauthorized"}), 403

    data = request.get_json()
    if not data:
        return jsonify({"message": "Invalid or missing payload"}), 400

    for record in data:
        order_id = record.get('orderId')
        tracking_number = record.get('trackingNumber')
        rx_status = record.get('rxStatus')
        shipping_carrier = record.get('shipCarrier')
        email = record.get('patientEmail', '')

    if not order_id or not tracking_number or not rx_status:
        return jsonify({"message": "Missing required fields"}), 400

    if order_id:
        order = Order.query.filter(Order.parent_order_id.is_(None)).filter_by(pharmacy_order_id=order_id).first()
        if not order:
            return jsonify({"message": f"Order not found for pharmacy OrderID {order_id} and Email {email}"}), 404

        order.tracking_number = tracking_number
        order.status = rx_status
        order.ups_status = rx_status
        order.shipping_carrier = shipping_carrier
        db.session.commit()
        print(f"Order marked succesfully with tracking number --> {tracking_number}")
        return jsonify({"message": "Event recieved succesfully"}), 200

    return jsonify({"message": "Order not found"}), 404

@pharmacy_webhook_routes.route('/the_pharmacy_hub_alert', methods=['POST'])
def the_pharmacy_hub_alert():
    api_key = request.headers.get('X-API-KEY')
    if not api_key:
        return jsonify({"message": "Unauthorized: Invalid or missing API key"}), 401
    if api_key != os.getenv('THE_PHARMACY_HUB_WEBHOOK_KEY'):
        return jsonify({"message": "Unauthorized"}), 403

    data = request.get_json()
    if not data:
        return jsonify({"message": "Invalid or missing payload"}), 400
    return jsonify({"message": "Event recieved succesfully"}), 200

@pharmacy_webhook_routes.route('/absolute_rx_pharmacy', methods=['POST'])
def absolute_rx_webhook():
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith("Bearer "):
        return jsonify({"message": "Unauthorized: Missing or invalid Authorization header"}), 401

    token = auth_header.split("Bearer ")[1]

    expected_token = os.getenv('ABSOLUTE_RX_KEY_WEBHOOK')
    if token != expected_token:
        return jsonify({"message": "Unauthorized: Invalid token"}), 403

    data = request.get_json()
    if not data:
        return jsonify({"message": "Invalid or missing payload"}), 400

    order = Order.query.get(data.get("metadata", ""))
    if order and data.get("event_type", "") == "order_received_tracking" and data.get("tracking_number", None):
        order.status = "Shipped"
        order.ups_status = "Shipped"
        order.tracking_number = data.get("tracking_number")
        db.session.commit()
        return jsonify({"message": "Event received successfully with tracking number"}), 200
    else:
        return jsonify({"message": "Event received successfully"}), 200

@pharmacy_webhook_routes.route('/boothwyn_pharmacy_tracking_alert', methods=['POST'])
def boothwyn_pharmacy_tracking_alert():
    api_key = request.headers.get('X-API-KEY')
    if not api_key:
        return jsonify({"message": "Unauthorized: Invalid or missing API key"}), 401
    if api_key != os.getenv('BOOTHWYN_WEBHOOK_KEY'):
        return jsonify({"message": "Unauthorized"}), 403

    data = request.get_json()
    if not data:
        return jsonify({"message": "Invalid or missing payload"}), 400

    tracking_number = data.get('trackingNumber')
    status = data.get('rxStatus')
    order_id = data.get('caseId')
    order = Order.query.get(order_id)
    if order:
        order.tracking_number = tracking_number
        order.status = status
        order.ups_status = status
        db.session.commit()
        return jsonify({"message": "Event recieved succesfully"}), 200
    else:
        return jsonify({"message": "Case not found"}), 404
