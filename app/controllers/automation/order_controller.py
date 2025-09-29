import logging
from flask import Blueprint, jsonify, request
from app.models import Order, ClientRecord
from app.database import db
from sqlalchemy import exc, func
from datetime import datetime
import bcrypt
from sqlalchemy.exc import SQLAlchemyError
from app.helpers.error_handler_helper import pydantic_validattion_handler
from pydantic import ValidationError

from app.helpers.login_helper import api_key_required
from app.helpers.users_helper import find_user
from app.helpers.practice_better_helper import *
from app.helpers.api_log_helper import create_api_log, update_api_log
from app.schemas import OrderSchema
from app.helpers.order_helper import add_order_notes_for_automation

order_automation_routes = Blueprint('order_automation_routes', __name__)
logger = logging.getLogger(__name__)

@order_automation_routes.before_request
def log_request_info():
    print(f"Request Received: {request.method} {request.path} at {datetime.utcnow()}")
    print(f"Request Headers: {request.headers}")
    print(f"Request Body: {request.get_data()}")

    if request.method in ['PUT', 'POST']:
        create_api_log(request)

@order_automation_routes.after_request
def log_response_info(response):
    status = response.status_code
    response_data = response.get_data()
    print(f"Response Status: {status}")
    print(f"Response Data: {response_data}")

    if request.method in ['PUT', 'POST']:
        update_api_log(status, response_data)

    return response

@order_automation_routes.route('/orders/<uuid:order_id>', methods=['GET'])
@api_key_required
def get_order(order_id):
    try:
        order = Order.query.get(order_id)
        if order:
            return jsonify({"order": order.to_dict()}), 200
        else:
            return jsonify({"error": "Order record not found."}), 404
    except Exception as e:
        return jsonify({"error":f"unexpected error occurred {str(e)}"}), 500


@order_automation_routes.route('/orders/order_notes', methods=['POST'])
@api_key_required
def add_order_note():
    data = request.get_json()
    try:
        medication = data.get('medication')
        order_date = data.get('order_date')
        client_record_id = data.get('client_id')
        orders = data.get('vials')
        add_order_notes_for_automation(medication.capitalize(), order_date, client_record_id, orders)
        return jsonify({"message": "Order Note posted successfully."}), 200
    except Exception as e:
        return jsonify({"error":f"unexpected error occurred {str(e)}"}), 500

@order_automation_routes.route('/customer', methods=['GET'])
@api_key_required
def get_customer():
    email = request.args.get('email', '').strip()
    try:
        client = ClientRecord.query.filter_by(email=email).first()
        if client:
            return jsonify({"message": "Customer fetched successfully.", "customer": client.to_dict()}), 200
        else:
            return jsonify({"error": "Customer not found."}), 404
    except Exception as e:
        return jsonify({"error":f"unexpected error occurred {str(e)}"}), 500


# @order_automation_routes.route('/orders', methods=['POST'])
# @api_key_required
# def create_order():
#     data = request.get_json()
#     email = data.get('email', '')

#     if not email:
#         return jsonify({"error": "Email is required!"}), 404

#     client = ClientRecord.query.filter_by(email=email).first()
#     if not client:
#         return jsonify({"error": "Client Record not found"}), 404

#     if not data:
#         return jsonify({"error": "Body payload is missing"}), 404

#     try:
#         order_data = OrderSchema(**data, client_record_id=client.id)
#         order = Order(
#             client_record_id=client.id,
#             order_date=order_data.order_date,
#             vial_size=order_data.vial_size,
#             initial_dose=order_data.initial_dose,
#             tracking_number=None,
#             status=order_data.status,
#             pharmacy=order_data.pharmacy,
#             shipping_carrier=None,
#             medication=order_data.medication,
#             units=order_data.units,
#             order_source="System Generated - Insurance",
#             quantity=1,
#             plan_duration=1,
#             order_json=data
#         )
#         db.session.add(order)
#         db.session.commit()
#         return jsonify({"message": "Order created successfully", "order_id": order.id}), 201
#     except SQLAlchemyError as e:
#         db.session.rollback()
#         return jsonify({"error": str(e)}), 500

#     except ValidationError as ve:
#         return pydantic_validattion_handler(ve)

#     except Exception as e:
#         db.session.rollback()
#         return jsonify({"error": f"An unexpected error occurred: {str(e)}"}), 500

@order_automation_routes.route('/orders', methods=['POST'])
@api_key_required
def create_order():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "Body payload is missing"}), 400

        invoice_id = data.get('invoice_id', '')
        medication = data.get('medication', '')
        dose = data.get('dose', '')

        if medication not in ['Zepbound', 'Wegovy']:
            return jsonify({"error": "Only Zepbound or Wegovy is required in medication."}), 400

        if not invoice_id:
            return jsonify({"error": "Missing 'invoice_id' in request body"}), 400

        pb_invoice = PbInvoice.query.filter_by(pb_invoice_id=invoice_id).first()

        if not pb_invoice:
            return jsonify({"error": "PbInvoice not found with provided invoice_id"}), 404

        if not pb_invoice.form_request:
            return jsonify({"error": "Associated FormRequest not found for the PbInvoice"}), 404

        form_request = pb_invoice.form_request
        form_request.medication = medication
        form_request.dose = dose
        db.session.commit()

        status, message = create_package_and_payment_plan(pb_invoice.id, True)

        client_record = form_request.client_record
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "user_id": "",
            "user_name": "Order Creation Webhook From Automation",
            "previous_status": "No Status",
            "new_status": True,
            "action": "Turned On For Follow-up Orders"
        }
        if not client_record.insurance_tracking:
            client_record.insurance_tracking = []
        client_record.insurance_tracking.append(log_entry)
        client_record.insurance = True
        db.session.commit()

        if status:
            return jsonify({
                "message": "Order created successfully",
            }), 201
        else:
            return jsonify({"error": message}), 404

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": f"Database error: {str(e)}"}), 500

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {str(e)}"}), 500

@order_automation_routes.route('/orders/add-tracking-detail', methods=['PUT'])
@api_key_required
def add_order_tracking_detail():
    data = request.get_json()
    try:
        email = data.get('email')
        order_date_str = data.get('order_date')

        if not (email and order_date_str):
            return jsonify({"error": "Email and Order Date must be present."}), 404

        try:
            order_date = datetime.strptime(order_date_str, "%m/%d/%Y")
        except ValueError:
            return jsonify({"error": "Invalid date format. Please use MM/DD/YYYY."}), 400

        client_record = ClientRecord.query.filter_by(email=email).first()

        if not client_record:
            return jsonify({"error": "Patient not found with email address."}), 404

        if client_record:
            order = Order.query.filter(
                    Order.client_record_id==client_record.id,
                    Order.parent_order_id.is_(None),
                    func.date(Order.order_date) == order_date
                ).first()

            if order:
                order.pharmacy = data.get('pharmacy')
                order.tracking_number = data.get('tracking_number')
                order.shipping_carrier = data.get('shipping_carrier')
                return jsonify({"message": "Order updated successfully", "order": order.to_dict()}), 200
            else:
                return jsonify({"error": "Order record not found."}), 404
        else:
            return jsonify({"error": "Client record not found."}), 404
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": f"Database error: {str(e)}"}), 500
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {str(e)}"}), 500

@order_automation_routes.route('/orders/<uuid:order_id>', methods=['PUT'])
@api_key_required
def update_order(order_id):
    data = request.get_json()
    try:
        order = Order.query.get(order_id)
        if order:
            if 'order_date' in data:
                order.order_date = datetime.strptime(data.get('order_date'), '%m/%d/%Y')
            if 'vial_size' in data:
                order.vial_size = data.get('vial_size')
            if 'initial_dose' in data:
                order.initial_dose = data.get('initial_dose')
            if 'units' in data:
                order.units = data.get('units')
            if 'tracking_number' in data:
                order.tracking_number = data.get('tracking_number')
            if 'status' in data:
                order.status = data.get('status')
            if 'pharmacy' in data:
                order.pharmacy = data.get('pharmacy')
            if 'shipping_carrier' in data:
                order.shipping_carrier = data.get('shipping_carrier')
            if 'medication' in data:
                order.medication = data.get('medication')

            db.session.commit()
            return jsonify({"message": "Order updated successfully", "order": order.to_dict()}), 200
        else:
            return jsonify({"error": "Order record not found."}), 404
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {str(e)}"}), 500