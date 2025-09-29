import logging
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import exc, or_, desc, asc, and_
from app.workers import save_invoices_to_db
from app.database import db
from datetime import datetime
from app.models import PbInvoice, VirtualFollowUp, ClientRecord, PbSession
from app.helpers.login_helper import token_required, api_key_required
from app.helpers.practice_better_helper import create_package_and_payment_plan, check_invoice_payment_status

pb_invoice_routes = Blueprint('pb_invoice_routes', __name__)
logger = logging.getLogger(__name__)

@pb_invoice_routes.route('/invoices/sync-invoices', methods=['GET'])
@api_key_required
@token_required
def sync_invoices(current_user):
    try:
       save_invoices_to_db.apply_async()
       return jsonify({"message": "Invoice sync queued successfully."}), 202
    except SQLAlchemyError as e:
        return jsonify({"error": "Database Error"}), 500

@pb_invoice_routes.route('/invoices/<uuid:invoice_id>', methods=['GET'])
@api_key_required
@token_required
def get_invoice(current_user, invoice_id):
    try:
        invoice = PbInvoice.query.get(invoice_id)
        if not invoice:
            return jsonify({"error": "Invoice not found"}), 404
        return invoice.to_dict(), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error retrieving invoice: {str(e)}")
        return jsonify({"error": "Database Error"}), 500

@pb_invoice_routes.route('/invoices/check-status/<uuid:invoice_id>', methods=['PUT'])
@api_key_required
@token_required
def get_status_invoice(current_user, invoice_id):
    try:
        invoice = PbInvoice.query.get(invoice_id)
        if not invoice:
            return jsonify({"error": "Invoice not found"}), 404
        message, status = check_invoice_payment_status(invoice.id)
        return jsonify({"inovice": invoice.to_dict(), "message": message}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error retrieving invoice: {str(e)}")
        return jsonify({"error": "Database Error"}), 500

@pb_invoice_routes.route('/invoices', methods=['POST'])
@api_key_required
@token_required
def create_invoice(current_user):
    data = request.get_json()
    try:
        invoice = PbInvoice(
            form_request_id=data.get('form_request_id'),
            pb_invoice_id=data.get('pb_invoice_id'),
            status=data.get('status', 'Unpaid')
        )
        db.session.add(invoice)
        db.session.commit()
        return jsonify({"message": "Invoice created successfully", "invoice": invoice.to_dict()}), 201
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error creating invoice: {str(e)}")
        return jsonify({"error": "Database Error"}), 500

@pb_invoice_routes.route('/invoices/<uuid:invoice_id>', methods=['PUT'])
@api_key_required
@token_required
def update_invoice(current_user, invoice_id):
    data = request.get_json()
    try:
        invoice = PbInvoice.query.get(invoice_id)
        if not invoice:
            return jsonify({"error": "Invoice not found"}), 404

        # Update fields if provided in request
        if 'form_request_id' in data:
            invoice.form_request_id = data.get('form_request_id')
        if 'pb_invoice_id' in data:
            invoice.pb_invoice_id = data.get('pb_invoice_id')
        if 'status' in data:
            invoice.status = data.get('status')

        db.session.commit()
        return jsonify({"message": "Invoice updated successfully", "invoice": invoice.to_dict()}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error updating invoice: {str(e)}")
        return jsonify({"error": "Database Error"}), 500

@pb_invoice_routes.route('/invoices/automation/<uuid:invoice_id>', methods=['PUT'])
@api_key_required
@token_required
def invoice_automation(current_user, invoice_id):
    data = request.get_json()
    try:
        invoice = PbInvoice.query.get(invoice_id)
        if not invoice:
            return jsonify({"error": "Invoice not found"}), 404

        if invoice.ic_status:
            return jsonify({"warning": "Invoice automation is already done."}), 409

        if not invoice.form_request_id:
            return jsonify({"warning": "Invoice has not associated with any IC form."}), 409

        status, message = create_package_and_payment_plan(invoice.id)
        if status:
            return jsonify({"message": message, "invoice": invoice.to_dict()}), 200
        else:
            return jsonify({"error": message, "invoice": invoice.to_dict()}), 400
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": "Database Error"}), 500

@pb_invoice_routes.route('/invoices/<uuid:invoice_id>', methods=['DELETE'])
@api_key_required
@token_required
def delete_invoice(current_user, invoice_id):
    try:
        invoice = PbInvoice.query.get(invoice_id)
        if not invoice:
            return jsonify({"error": "Invoice not found"}), 404

        db.session.delete(invoice)
        db.session.commit()
        return jsonify({"message": "Invoice deleted successfully"}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error deleting invoice: {str(e)}")
        return jsonify({"error": "Database Error"}), 500


@pb_invoice_routes.route('/invoices/associate/<uuid:pb_invoice_id>/virtual_follow_up/<uuid:virtual_follow_up_id>', methods=['PUT'])
@api_key_required
@token_required
def get_invoice_associate(current_user, pb_invoice_id, virtual_follow_up_id):
    try:
        pb_invoice = PbInvoice.query.get(pb_invoice_id)
        virtual_follow_up = VirtualFollowUp.query.get(virtual_follow_up_id)
        pb_invoice.virtual_follow_up_id = virtual_follow_up.id
        db.session.commit()
        return jsonify({"message": "Invoice associated successfully", "form_request": virtual_follow_up.to_dict()}), 200
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error retrieving invoices: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving invoices: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

@pb_invoice_routes.route('/invoices/client/<client_record_id>', methods=['GET'])
@api_key_required
@token_required
def get_client_invoices(current_user, client_record_id):
    try:
        # records = PbInvoice.query.outerjoin(
        #     PbSession, PbInvoice.id == PbSession.pb_invoice_id
        # ).filter(and_(
        #     PbInvoice.client_record_id == client_record_id,
        #     PbInvoice.form_request_id.is_(None),
        #     PbInvoice.virtual_follow_up_id.is_(None),
        #     PbSession.pb_invoice_id.is_(None)
        # )).all()
        records = PbInvoice.query.outerjoin(
            PbSession, PbInvoice.id == PbSession.pb_invoice_id
        ).filter(and_(
            PbInvoice.client_record_id == client_record_id,
            PbInvoice.form_request_id.is_(None),
        )).all()

        return jsonify([record.to_dict() for record in records]), 200
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error retrieving invoices: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving invoices: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

@pb_invoice_routes.route('/invoices', methods=['GET'])
@api_key_required
@token_required
def get_invoices(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        sort_by = request.args.get('sort_by', 'date_created').strip()
        first_name = request.args.get('first_name', '').strip()
        last_name = request.args.get('last_name', '').strip()
        status = request.args.get('status', '').strip()
        sort_order = request.args.get('sort_order', 'desc').strip()
        email = request.args.get('email', '').strip()
        date_created_gte = request.args.get('date_created_gte', '').strip()
        date_created_lte = request.args.get('date_created_lte', '').strip()
        client_record_id = request.args.get('client_record_id', '').strip()
        refunded = request.args.get('refunded', '').strip()

        invoices_query = PbInvoice.query
        column = getattr(PbInvoice, sort_by)
        order_func = desc if sort_order == 'desc' else asc

        try:
            date_created_gte = datetime.strptime(date_created_gte, '%m/%d/%Y') if date_created_gte else None
            date_created_lte = datetime.strptime(date_created_lte, '%m/%d/%Y') if date_created_lte else None
        except ValueError:
            return jsonify({"error": "Invalid date format. Use MM/DD/YYYY."}), 400

        if date_created_gte and date_created_lte and date_created_gte > date_created_lte:
            return jsonify({"error": "session_date_gte cannot be after session_date_lte."}), 400

        if date_created_gte and date_created_lte:
            date_created_gte = date_created_gte.replace(hour=0, minute=0, second=0, microsecond=0)
            date_created_lte = date_created_lte.replace(hour=23, minute=59, second=59, microsecond=999999)
            invoices_query = invoices_query.filter(PbInvoice.date_created.between(date_created_gte, date_created_lte))

        if first_name:
            ids = ClientRecord.query.filter(ClientRecord.first_name.ilike(f'%{first_name}%')).all()
            id_list = [record.id for record in ids]
            if not id_list:
                return jsonify({"pagination": {}, "form_requests": []}), 200
            invoices_query = invoices_query.filter(PbInvoice.client_record_id.in_(id_list))

        if last_name:
            ids = ClientRecord.query.filter(ClientRecord.last_name.ilike(f'%{last_name}%')).all()
            id_list = [record.id for record in ids]
            if not id_list:
                return jsonify({"pagination": {}, "form_requests": []}), 200
            invoices_query = invoices_query.filter(PbInvoice.client_record_id.in_(id_list))

        if email:
            ids = ClientRecord.query.filter(ClientRecord.email.ilike(f'%{email}%')).all()
            id_list = [record.id for record in ids]
            if not id_list:
                return jsonify({"pagination": {}, "form_requests": []}), 200
            invoices_query = invoices_query.filter(PbInvoice.client_record_id.in_(id_list))

        if status:
            invoices_query = invoices_query.filter_by(status=status)

        if client_record_id:
            invoices_query = invoices_query.filter_by(client_record_id=client_record_id)

        if refunded:
            if refunded == "true":
                invoices_query = invoices_query.filter_by(refunded = True)
            else:
                invoices_query = invoices_query.filter_by(refunded = False)

        invoices_query = invoices_query.order_by(order_func(column))
        invoices = invoices_query.paginate(page=page, per_page=per_page)
        invoices_json = [record.to_dict() for record in invoices.items]
        pagination_data = {
            "total_count": invoices.total,
            "page": page,
            "per_page": per_page,
            "total_pages": invoices.pages,
            "prev_page": url_for('pb_invoice_routes.get_invoices', page=invoices.prev_num, per_page=per_page) if invoices.has_prev else None,
            "next_page": url_for('pb_invoice_routes.get_invoices', page=invoices.next_num, per_page=per_page) if invoices.has_next else None,
        }

        response_data = {
            "invoices": invoices_json,
            "pagination": pagination_data
        }

        return jsonify(response_data), 200
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error retrieving invoices: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving invoices: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500
