import logging
from flask import Blueprint, jsonify, request
from app.models import PbInvoice, ClientRecord, Order, PbSession, get_tags, FormRequest
from app.database import db
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import desc

from app.helpers.practice_better_helper import get_paid_invoice_date_amount
from app.helpers.login_helper import api_key_required
from app.services import create_manual_invoice, update_ygt_insurance_sheet
from app.helpers.practice_better_helper import check_invoice_payment_status
from app.helpers.api_log_helper import create_api_log, update_api_log

invoice_routes = Blueprint('invoice_routes', __name__)
logger = logging.getLogger(__name__)

@invoice_routes.before_request
def log_request_info():
    print(f"Request Received: {request.method} {request.path} at {datetime.utcnow()}")
    print(f"Request Headers: {request.headers}")
    print(f"Request Body: {request.get_data()}")

    if request.method in ['PUT', 'POST']:
        create_api_log(request)

@invoice_routes.after_request
def log_response_info(response):
    status = response.status_code
    response_data = response.get_data()
    print(f"Response Status: {status}")
    print(f"Response Data: {response_data}")

    if request.method in ['PUT', 'POST']:
        update_api_log(status, response_data)

    return response

@invoice_routes.route('/invoices/check-status/<uuid:invoice_id>', methods=['PUT'])
@api_key_required
def get_status_invoice(invoice_id):
    try:
        invoice = PbInvoice.query.get(invoice_id)
        if not invoice:
            return jsonify({"error": "Invoice not found"}), 404
        message, status = check_invoice_payment_status(invoice.id)
        if status:
            payment_status = "paid"
        else:
            payment_status = "unpaid"
        return jsonify({"status": payment_status, "message": message, "inovice": invoice.to_dict()}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error retrieving invoice: {str(e)}")
        return jsonify({"error": "Database Error"}), 500


@invoice_routes.route('/invoices/create-invoice', methods=['PUT'])
@api_key_required
def create_invoice():
    data = request.get_json()

    form_id = data.get('form_id', '').strip()
    description = data.get('description', '').strip()
    medication = data.get('medication', '').strip()
    amount = data.get('amount', '').strip()
    invoice_footer = data.get('invoice_footer', '').strip()

    if not form_id:
        return jsonify({"error": "Form Id is required"}), 400
    if not description:
        return jsonify({"error": "Description is required"}), 400
    if not medication:
        return jsonify({"error": "Medication is required"}), 400
    if not amount:
        return jsonify({"error": "Amount is required"}), 400

    try:
        amount = float(amount)
        if amount <= 0:
            raise ValueError
    except ValueError:
        return jsonify({"error": "Amount must be a positive number"}), 400

    form_request = FormRequest.query.filter_by(form_request_id=form_id).first()
    if not form_request:
        return jsonify({"error": "FormRequest is not found"}), 404

    if form_request.pb_invoice:
        return jsonify(
            {
                "error": "PbInvoice is already created for inusrance form request.",
                "invoice_status": form_request.pb_invoice.status,
                "refunded": form_request.pb_invoice.refunded
            }
        ), 404

    client_record = form_request.client_record
    status, message, pb_invoice_id, invoice_id, pb_response = create_manual_invoice(client_record.id, form_request.id, medication, description, invoice_footer, amount)
    if status:
        data_dict = {'Invoice Created ID': pb_invoice_id }
        sheet_status = update_ygt_insurance_sheet(form_request.form_request_id, data_dict)
        return jsonify({"message": message, "invoice_id": invoice_id, "pb_response": pb_response,}), 200
    else:
        return jsonify({"error": message}), 500

@invoice_routes.route('/invoice-details/<email>', methods=['GET'])
@api_key_required
def client_invoice_details(email):
    try:
        client = ClientRecord.query.filter_by(email=email).first()
        if not client:
            return jsonify({"error": "Client not found"}), 404

        now = datetime.utcnow()
        invoice = PbInvoice.query.filter_by(client_record_id=client.id).order_by(desc(PbInvoice.date_created)).first()
        latest_order = Order.query.filter(Order.client_record_id == client.id).order_by(desc(Order.created_at)).first()
        package = client.pb_client_packages[0].name if client.pb_client_packages else None
        future_session = PbSession.query.filter(
            PbSession.client_record_id == client.id,
            PbSession.session_date > now,
        ).first()
        names = get_tags(client.related_tags)
        if "Sts_cancelled" in names:
            tag_name = "Sts_cancelled"
        else:
            tag_name = ""
        payment_date, amount, invoice_created = get_paid_invoice_date_amount(invoice.pb_invoice_metadata)
        invoice_data = [{
            "invoice_status": invoice.status,
            "invoice_created": invoice_created,
            "payment_date": payment_date,
            "amount": amount,
            "package": package,
            "pb_program_cancelled": tag_name,
            "last_order_placed": latest_order.order_date if latest_order else "NO",
            "future_sessions": "Yes" if future_session else "No"
        }]

        return jsonify({"invoices": invoice_data}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

