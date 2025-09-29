import logging
from flask import Blueprint, jsonify, request, url_for
from datetime import datetime
from sqlalchemy import func, or_

from app.models import  ClientRecord, Order, PbInvoice, PbSession
from app.database import db
from app.helpers.login_helper import api_key_required
from app.helpers.api_log_helper import create_api_log, update_api_log

client_automation_routes = Blueprint('client_automation_routes', __name__)
logger = logging.getLogger(__name__)

@client_automation_routes.before_request
def log_request_info():
    print(f"Request Received: {request.method} {request.path} at {datetime.utcnow()}")
    print(f"Request Headers: {request.headers}")
    print(f"Request Body: {request.get_data()}")

    if request.method in ['PUT', 'POST', 'DELETE']:
        create_api_log(request)

@client_automation_routes.after_request
def log_response_info(response):
    status = response.status_code
    response_data = response.get_data()
    print(f"Response Status: {status}")
    print(f"Response Data: {response_data}")

    if request.method in ['PUT', 'POST', 'DELETE']:
        update_api_log(status, response_data)

    return response

@client_automation_routes.route("/clients/<client_id>/cancel_client_services", methods=["PUT"])
@api_key_required
def cancel_client_services(client_id):
    from app.workers.jobs.practice_better_job import (
        update_client_tag,
        retreive_and_cancel_client_packages,
    )

    try:
        client_record = ClientRecord.query.get(client_id)
        if not client_record:
            return jsonify({"error": "Client Record not found"}), 404

        client_record.is_active = False
        client_record.related_tags = ["67a0afb6105dfa0e04815cc7"]
        db.session.commit()
        update_client_tag.apply_async(args=[client_id, "67a0afb6105dfa0e04815cc7"])

        retreive_and_cancel_client_packages.apply_async(args=[client_id])

        return jsonify({"message": "Client services will be cancelled shortly!"}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Internal Server Error"}), 500


@client_automation_routes.route("/clients/<client_id>/cancel_client_sessions", methods=["DELETE"])
@api_key_required
def cancel_client_sessions(client_id):
    from app.workers.jobs.practice_better_job import retreive_and_cancel_client_sessions

    try:
        client_record = ClientRecord.query.get(client_id)
        if not client_record:
            return jsonify({"error": "Client Record not found"}), 404

        retreive_and_cancel_client_sessions.apply_async(args=[client_id])

        return jsonify({"message": "Client sessions will be cancelled shortly!"}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Internal Server Error"}), 500

@client_automation_routes.route('/clients/update-sheet', methods=['GET'])
@api_key_required
def update_google_sheet():
    from app.workers.client_record_worker import update_sheet_for_client_details
    try:
        email = request.args.get('email', '').strip().lower()
        client_record_id = request.args.get('client_record_id', '').strip()
        query = ClientRecord.query

        if not(email or client_record_id):
            return jsonify({"error": "Email or client_record_id is required!"}), 404

        if email:
            query = query.filter_by(email=email)
        elif client_record_id:
            query = query.filter_by(id=client_record_id)

        client_record = query.first()

        if client_record:
            first_last_order = (
                Order.query
                .with_entities(
                    func.min(Order.order_date).label("first_order_date"),
                    func.max(Order.order_date).label("last_order_date")
                )
                .filter(
                    Order.client_record_id == client_record.id,
                    (or_(Order.is_deleted == False, Order.is_deleted.is_(None))),
                    Order.parent_order_id == None
                )
                .first()
            )
            latest_incoming_session = (
                PbSession.query
                .filter(
                    PbSession.client_record_id == client_record.id,
                    PbSession.cancelled == False,
                    PbSession.session_date >= datetime.utcnow()
                )
                .order_by(PbSession.session_date.asc())  # Soonest upcoming session
                .first()
            )
            if client_record.id_uploaded:
                method = "Manually Uploaded"
            elif client_record.stripe_verification:
                method = "Stripe Verification"
            else:
                method = "Not Done"
            first_order_date, last_order_date = first_last_order
            other_details = {
                "First Order?": "Yes" if first_order_date else "No",
                "First Order Date": first_order_date.strftime("%m/%d/%Y %H:%M:%S") if first_order_date else '',
                "Last Order Date": last_order_date.strftime("%m/%d/%Y %H:%M:%S") if last_order_date else '',
                "Future Session Date": latest_incoming_session.session_date.strftime("%m/%d/%Y %H:%M:%S") if latest_incoming_session else '',
                "ID Uploaded": (client_record.id_uploaded or client_record.stripe_verification),
                "Verification Method": method
            }
            update_sheet_for_client_details.apply_async(args=[client_record.email, other_details])
            return jsonify({"meta-details": other_details, "client_record": client_record.to_report()}), 200
        else:
            return jsonify({"error": "Customer not found."}), 404
    except Exception as e:
        return jsonify({"error": f"Unexpected error occurred: {str(e)}"}), 500

@client_automation_routes.route('/clients', methods=['GET'])
@api_key_required
def get_customer_details():
    try:
        email = request.args.get('email', '').strip().lower()
        mobile_phone = request.args.get('phone_number', '').strip()
        query = ClientRecord.query

        if not (email or mobile_phone):
            return jsonify({"error": "Email or Phone number is required."}), 404

        if email:
            query = query.filter_by(email=email)

        if mobile_phone:
            query = query.filter_by(phone_number_kc=mobile_phone)

        client_record = query.first()

        if client_record:
            return jsonify({"client_record": client_record.to_report()}), 200
        else:
            return jsonify({"error": "Customer not found."}), 404
    except Exception as e:
        return jsonify({"error": f"Unexpected error occurred: {str(e)}"}), 500


@client_automation_routes.route('/clients-orders', methods=['GET'])
@api_key_required
def get_customer():
    try:
        email = request.args.get('email', '').strip().lower()
        mobile_phone = request.args.get('phone_number', '').strip()
        orders_query = Order.query.filter(Order.parent_order_id.is_(None))

        if not (email or mobile_phone):
            return jsonify({"error": "Email or Phone number is required."}), 404

        if email:
            client_record = ClientRecord.query.filter_by(email=email).first()
            if client_record:
                orders_query = orders_query.filter_by(client_record_id=client_record.id)
            else:
                return jsonify({"error": "No client record found with email!"}), 404

        if mobile_phone:
            client_record = ClientRecord.query.filter_by(phone_number_kc=mobile_phone).first()
            if client_record:
                orders_query = orders_query.filter_by(client_record_id=client_record.id)
            else:
                return jsonify({"error": "No client record found with mobile phone!"}), 404

        order_details = orders_query.order_by(Order.order_date.desc()).all()
        if order_details:
            return jsonify({"order_details": [order.to_report() for order in order_details]}), 200
        else:
            return jsonify({"error": "No orders found!"}), 404

    except Exception as e:
        return jsonify({"error": f"Unexpected error occurred: {str(e)}"}), 500

@client_automation_routes.route('/api/invoices', methods=['GET'])
@api_key_required
def get_client_invoices():
    try:
        client_id = request.args.get('client_id')
        status = request.args.get('status')
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)

        if not client_id:
            return jsonify({"error": "ClientRecordId is required."}), 404

        invoice_query = PbInvoice.query.filter_by(client_record_id=client_id)

        if status:
            invoice_query = invoice_query.filter_by(status=status)

        invoices = invoice_query.paginate(page=page, per_page=per_page)
        invoices_json = [record.to_dict() for record in invoices.items]
        pagination_data = {
            "total_count": invoices.total,
            "page": page,
            "per_page": per_page,
            "total_pages": invoices.pages,
            "prev_page": url_for('client_automation_routes.get_client_invoices', page=invoices.prev_num, per_page=per_page) if invoices.has_prev else None,
            "next_page": url_for('client_automation_routes.get_client_invoices', page=invoices.next_num, per_page=per_page) if invoices.has_next else None,
        }
        response_data = {
            "invoices": invoices_json,
            "pagination": pagination_data
        }
        return jsonify(response_data), 200
    except Exception as e:
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500
