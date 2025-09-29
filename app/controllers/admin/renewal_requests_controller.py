import logging
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import exc, or_, desc, asc, cast, Date
from app.database import db
from datetime import datetime
from app.models import PbInvoice, RenewalRequest, Package
from app.schemas import RenewalRequestCreate, RenewalRequestUpdate
from app.services import *
from app.helpers.login_helper import token_required, api_key_required
from pydantic import ValidationError
from app.helpers.practice_better_helper import check_invoice_payment_status
from app.workers.renewal_request_worker import create_session_series
from app.helpers.medication_dose_helper import (
    LONGEVITY_MEDICATIONS_WITH_STACKS,
)

renewal_requests_routes = Blueprint('renewal_requests_routes', __name__)
logger = logging.getLogger(__name__)

@renewal_requests_routes.route('/renewal-requests/packages', methods=['GET'])
@api_key_required
@token_required
def get_renewal_request_packages(current_user):
    packages1 = Package.query.filter(
        Package.plan == 'Month to month',
        Package.is_active == True,
        Package.invoice_amount_boothwyn > 0,
    )
    packages2 = Package.query.filter(
        Package.plan == "Month to month",
        Package.is_active.is_(True),
        Package.medication.in_(LONGEVITY_MEDICATIONS_WITH_STACKS),
        Package.invoice_amount > 0,
    )
    packages = packages1.union(packages2).all()
    response = []
    for package in packages:
        if package.medication in LONGEVITY_MEDICATIONS_WITH_STACKS:
            price = package.invoice_amount
        else:
            price = package.invoice_amount_boothwyn

        response.append({
            "id": str(package.id),
            "name": package.pb_package.name if package.pb_package else None,
            "medication": package.medication,
            "price": price
        })
    return jsonify(response), 200

def update_request(renewal_request, data):
    validated_data = RenewalRequestUpdate(**data)

    if validated_data.package_id:
        package = Package.query.get(validated_data.package_id)
        if not package:
            raise ValueError("Package not found")
        if not package.invoice_amount_boothwyn or package.invoice_amount_boothwyn <= 0:
            raise ValueError("Invalid package: Invoice Amount (Boothwyn) must be greater than zero")
        renewal_request.package_id = validated_data.package_id

    renewal_request.dose = validated_data.dose
    renewal_request.message_to_patient = validated_data.message_to_patient

    db.session.commit()
    print("Updated renewal request data")
    update_session_note("6810a41466725d4ba0f31552", renewal_request.client_record_id, None, None, renewal_request)
    return validated_data.package_id

@renewal_requests_routes.route('/renewal-requests/<uuid:renewal_request_id>/create-session-series', methods=['PUT'])
@api_key_required
@token_required
def renewal_request_session_series(current_user, renewal_request_id):
    renewal_request = RenewalRequest.query.get(renewal_request_id)
    if renewal_request.session_series_id:
        return jsonify({"warning": "Session Series is already created."}), 400
    else:
        if renewal_request.status == "completed":
            status = create_session_series(renewal_request.id)
            if status:
                return jsonify({"message": "Session Series created successfully."}), 200
            else:
                return jsonify({"error": "Might be some issue with PB apis."}), 400
        else:
            return jsonify({"warning": "RenewalRequest is not completed yet."}), 400

@renewal_requests_routes.route('/renewal-requests/invoice/<uuid:renewal_request_id>', methods=['PUT'])
@api_key_required
@token_required
def invoice_renewal_request(current_user, renewal_request_id):
    data = request.get_json()
    try:
        renewal_request = RenewalRequest.query.get(renewal_request_id)
        if not renewal_request:
            return jsonify({"error": "Renewal Request not found"}), 400

        old_package_id = renewal_request.package_id

        if renewal_request.pb_invoice and renewal_request.pb_invoice.status == "paid":
            return jsonify({"error": "Pb Invoice associated with Renewal Request is already paid."}), 400

        if renewal_request.pb_invoice:
            logger.warning("Deleting invoice...")
            message, invoice_status = check_invoice_payment_status(renewal_request.pb_invoice_id)

            if not invoice_status:
                try:
                    new_package_id = update_request(renewal_request, data)
                except ValueError as ve:
                    return jsonify({"error": str(ve)}), 400

                if old_package_id == new_package_id:
                    return jsonify({"message": "Renewal Request updated successfully."}), 200

                delete_client_invoice(renewal_request.pb_invoice.pb_invoice_id)
                logger.warning("Deleted invoice!")

                status, message = create_renewal_invoice(renewal_request)
                if status:
                    return jsonify({
                        "message": "Deleted old invoice and created new invoice successfully.",
                        "renewal_request": renewal_request.to_dict()
                    }), 201
                else:
                    return jsonify({"error": "Might be some issue with PB"}), 409
            else:
                return jsonify({"error": "PbInvoice associated with Renewal Request is already paid. Check live on PB."}), 400

        else:
            try:
                new_package_id = update_request(renewal_request, data)
            except ValueError as ve:
                return jsonify({"error": str(ve)}), 400

            if old_package_id == new_package_id:
                return jsonify({"message": "Renewal Request updated successfully."}), 200

            status, message = create_renewal_invoice(renewal_request)
            if status:
                return jsonify({
                    "message": message,
                    "renewal_request": renewal_request.to_dict()
                }), 201
            else:
                return jsonify({"error": "Might be some issue with PB"}), 409

    except ValidationError as ve:
        logger.exception("Validation error while creating Renewal Request")
        return jsonify({"validation_error": ve.errors()}), 422

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.exception("Database error while creating Renewal Request")
        return jsonify({"error": "Database error", "details": str(e)}), 500

    except Exception as ex:
        logger.exception("Unexpected error")
        return jsonify({"error": "Unexpected error", "details": str(ex)}), 500

@renewal_requests_routes.route('/renewal-requests', methods=['POST'])
@api_key_required
@token_required
def create_renewal_request(current_user):
    data = request.get_json()
    try:
        validated_data = RenewalRequestCreate(**data)
        package = Package.query.get(validated_data.package_id)
        if not package:
            return jsonify({"error": "Package not found"}), 400
        if (
            (not package.invoice_amount_boothwyn or package.invoice_amount_boothwyn <= 0) and
            (not package.invoice_amount or package.invoice_amount <= 0)
        ):
            return jsonify({
                "error": "Invalid package: Invoice amount is missing or not greater than zero"
            }), 400

        renewal_request = RenewalRequest(
            client_record_id=validated_data.client_record_id,
            package_id=validated_data.package_id,
            pb_invoice_id=validated_data.pb_invoice_id,
            order_id=validated_data.order_id,
            created_by_user_id=validated_data.created_by_user_id,
            status=validated_data.status,
            dose=validated_data.dose,
            message_to_patient=validated_data.message_to_patient,
            creator=validated_data.creator
        )
        db.session.add(renewal_request)
        db.session.commit()
        api_status, note_id = create_session_note("6810a41466725d4ba0f31552", renewal_request.client_record_id, None, None, renewal_request, '')
        if api_status:
            renewal_request.session_note_id = note_id
            db.session.commit()
        status, message = create_renewal_invoice(renewal_request)
        if status:
            message = "Renewal Request and PbInvoice created successfully"
        else:
            message = "Renewal Request created successfully"
        return jsonify({
            "message": message,
            "renewal_request": renewal_request.to_dict()
        }), 201
    except ValidationError as ve:
        logger.exception("Validation error while creating Renewal Request")
        return jsonify({
            "validation_error": ve.errors()
        }), 422
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.exception("Database error while creating Renewal Request")
        return jsonify({
            "error": "Database error",
            "details": str(e)
        }), 500
    except Exception as ex:
        logger.exception("Unexpected error")
        return jsonify({
            "error": "Unexpected error",
            "details": str(ex)
        }), 500

@renewal_requests_routes.route('/renewal-requests/<uuid:renewal_request_id>', methods=['PUT'])
@api_key_required
@token_required
def update_renewal_request(current_user, renewal_request_id):
    data = request.get_json()
    renewal_request = RenewalRequest.query.get(renewal_request_id)
    if not renewal_request:
        return jsonify({"error": "Renewal Request not found"}), 404
    try:
        validated_data = RenewalRequestUpdate(**data)
        if validated_data.package_id:
            package = Package.query.get(validated_data.package_id)
            if not package:
                return jsonify({"error": "Package not found"}), 400
            if not package.invoice_amount_boothwyn or package.invoice_amount_boothwyn <= 0:
                return jsonify({"error": "Invalid package: Invoice Amount (Boothwyn) must be greater than zero"}), 400
            renewal_request.package_id = validated_data.package_id

        if validated_data.dose is not None:
            renewal_request.dose = validated_data.dose
        db.session.commit()
        return jsonify({
            "message": "Renewal Request updated successfully",
            "renewal_request": renewal_request.to_dict()
        }), 200
    except ValidationError as ve:
        logger.exception("Validation error while updating Renewal Request")
        return jsonify({
            "validation_error": ve.errors()
        }), 422
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.exception("Database error while updating Renewal Request")
        return jsonify({
            "error": "Database error",
            "details": str(e)
        }), 500
    except Exception as ex:
        logger.exception("Unexpected error during update")
        return jsonify({
            "error": "Unexpected error",
            "details": str(ex)
        }), 500

@renewal_requests_routes.route('/renewal-requests', methods=['GET'])
@api_key_required
@token_required
def get_renewal_requests(current_user):
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    client_record_id = request.args.get('client_record_id')
    status = request.args.get('status', '').strip()
    first_name = request.args.get('first_name', '').strip()
    last_name = request.args.get('last_name', '').strip()
    email = request.args.get('email', '').strip()
    invoice_status = request.args.get('invoice_status', '').strip()
    session_series = request.args.get('session_series', '').strip()
    refunded = request.args.get('refunded', '').strip()
    creator = request.args.get('creator', '').strip()
    sort_by = request.args.get('sort_by', 'created_at').strip()
    sort_order = request.args.get('sort_order', 'desc').strip()

    renewal_query = RenewalRequest.query

    if session_series == "pending":
        renewal_query = renewal_query.filter_by(status="completed", session_series_id=None)

    if first_name:
        ids = ClientRecord.query.filter(
            ClientRecord.first_name.ilike(f'%{first_name}%')
        ).all()
        id_list = [record.id for record in ids]
        renewal_query = renewal_query.filter(RenewalRequest.client_record_id.in_(id_list))

    if last_name:
        ids = ClientRecord.query.filter(
            ClientRecord.last_name.ilike(f'%{last_name}%')
        ).all()
        id_list = [record.id for record in ids]
        renewal_query = renewal_query.filter(RenewalRequest.client_record_id.in_(id_list))

    if email:
        ids = ClientRecord.query.filter(ClientRecord.email.ilike(f'%{email}%')).all()
        id_list = [record.id for record in ids]
        renewal_query = renewal_query.filter(RenewalRequest.client_record_id.in_(id_list))

    if status:
        renewal_query = renewal_query.filter_by(status=status)

    if client_record_id:
        renewal_query = renewal_query.filter_by(client_record_id=client_record_id)

    if creator:
        renewal_query = renewal_query.filter_by(creator=creator)

    if refunded or invoice_status:
        renewal_query = renewal_query.join(PbInvoice)

        if refunded:
            is_refunded = refunded.lower() == "true"
            renewal_query = renewal_query.filter(PbInvoice.refunded == is_refunded)

        if invoice_status:
            renewal_query = renewal_query.filter(func.lower(PbInvoice.status) == invoice_status.lower())

    try:
        column = getattr(RenewalRequest, sort_by)
        order_func = desc if sort_order == 'desc' else asc
        renewal_query = renewal_query.order_by(order_func(column))
    except AttributeError:
        return jsonify({"error": f"Invalid sort_by field: {sort_by}"}), 400

    try:
        paginated = renewal_query.paginate(page=page, per_page=per_page)
        renewal_json = [r.to_dict() for r in paginated.items]

        pagination_data = {
            "total_count": paginated.total,
            "page": page,
            "per_page": per_page,
            "total_pages": paginated.pages,
            "prev_page": url_for('renewal_requests_routes.get_renewal_requests', page=paginated.prev_num, per_page=per_page, _external=True) if paginated.has_prev else None,
            "next_page": url_for('renewal_requests_routes.get_renewal_requests', page=paginated.next_num, per_page=per_page, _external=True) if paginated.has_next else None,
        }
        return jsonify({"pagination": pagination_data, "renewal_requests": renewal_json}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": "Database Error", "details": str(e)}), 500
    except Exception as e:
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500

@renewal_requests_routes.route('/renewal-requests/<uuid:renewal_request_id>', methods=['GET'])
@api_key_required
@token_required
def get_single_renewal_request(current_user, renewal_request_id):
    try:
        renewal_request = RenewalRequest.query.get(renewal_request_id)
        if not renewal_request:
            return jsonify({"error": "Renewal request not found"}), 404

        return jsonify(renewal_request.to_dict()), 200

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": "Database Error", "details": str(e)}), 500
    except Exception as e:
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500