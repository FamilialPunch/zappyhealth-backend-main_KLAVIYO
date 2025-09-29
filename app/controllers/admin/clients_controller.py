import logging
from flask import Blueprint, jsonify, request, url_for,make_response, session
from app.models import ClientRecord, Session, Tag
from app.services import deactivate_client, get_client
from app.database import db
from sqlalchemy import exc, func, or_, and_
from datetime import datetime
import bcrypt
import json
from sqlalchemy.exc import SQLAlchemyError
from app.helpers.login_helper import token_required, api_key_required
from config import settings
from app.workers.jobs.practice_better_job import sync_client_form_requests_job
from app.services import send_sms_and_email_for_identity_verification_link

client_routes = Blueprint('client_routes', __name__)
logger = logging.getLogger(__name__)


@client_routes.route('/tags', methods=['GET'])
@api_key_required
@token_required
def get_tags(current_user):
    tags = Tag.query.all()
    tags_dict = [tag.to_dict() for tag in tags]
    return jsonify(tags_dict), 200

@client_routes.route("/clients/<client_id>/send_verification_link", methods=['POST'])
@api_key_required
@token_required
def send_verification_link(current_user, client_id):
    client_record = ClientRecord.query.get(client_id)
    if not client_record:
            return jsonify({"error": "Client Record not found"}), 404
    status = send_sms_and_email_for_identity_verification_link(client_record.id)
    if status:
        return jsonify({"message": "Verification link sent Successfully."}), 200
    else:
        return jsonify({"error": "Something Went Wrong with services."}), 404

@client_routes.route("/clients/<client_id>/insurance_tracking", methods=['POST'])
@api_key_required
@token_required
def insurance_tracking(current_user, client_id):
    client_record = ClientRecord.query.get(client_id)
    if not client_record:
        return jsonify({"error": "Client Record not found"}), 404

    data = request.get_json()
    if "insurance" not in data:
        return jsonify({"error": "Missing 'insurance' field"}), 400

    new_status = bool(data["insurance"])
    old_status = bool(client_record.insurance)

    if new_status == old_status:
        action_word = "turned on" if old_status else "turned off"
        return jsonify({
            "warning": f"Insurance status is already {action_word}.",
            "current_status": old_status
        }), 409

    client_record.insurance = new_status
    action = "turned on" if new_status else "turned off"
    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "user_id": str(current_user.id),
        "user_name": f"{current_user.first_name} {current_user.last_name}",
        "previous_status": old_status,
        "new_status": new_status,
        "action": action
    }
    if not client_record.insurance_tracking:
        client_record.insurance_tracking = []

    client_record.insurance_tracking.append(log_entry)
    db.session.commit()

    return jsonify({
        "message": "Insurance status updated successfully",
        "insurance": client_record.insurance,
        "tracking": client_record.insurance_tracking
    }), 200

@client_routes.route('/clients', methods=['GET'])
@api_key_required
@token_required
def get_clients(current_user):
    try:
        first_name = request.args.get('first_name', '').strip()
        last_name = request.args.get('last_name', '').strip()
        mobile_phone = request.args.get('mobile_phone', '').strip()
        email = request.args.get('email', '').strip()
        tags = request.args.get('tags', '').strip()
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)

        query = ClientRecord.query

        if tags:
            query = query.filter(and_(*[ClientRecord.related_tags.any(tag) for tag in tags.split(',')]))

        if first_name:
           query = query.filter(ClientRecord.first_name.ilike(f'%{first_name}%'))

        if last_name:
           query = query.filter(ClientRecord.last_name.ilike(f'%{last_name}%'))

        if mobile_phone:
            query = query.filter(ClientRecord.mobile_phone.ilike(f'%{mobile_phone}%'))
        if email:
            query = query.filter(ClientRecord.email.ilike(f'%{email}%'))

        client_records = query.paginate(page=page, per_page=per_page)
        client_records_json = [record.to_dict() for record in client_records.items]

        pagination_data = {
            "total_count": client_records.total,
            "page": page,
            "per_page": per_page,
            "total_pages": client_records.pages,
            "prev_page": url_for('client_routes.get_clients', page=client_records.prev_num, per_page=per_page) if client_records.has_prev else None,
            "next_page": url_for('client_routes.get_clients', page=client_records.next_num, per_page=per_page) if client_records.has_next else None,
        }

        response_data = {
            "clients": client_records_json,
            "pagination": pagination_data
        }

        return jsonify(response_data), 200
    except exc.SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error retrieving clients: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving clients: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

@client_routes.route('/clients/<client_id>', methods=['GET'])
@api_key_required
@token_required
def get_client(current_user, client_id):
    client = ClientRecord.query.get_or_404(client_id)
    return client.to_dict()

@client_routes.route('/client-sessions/<client_id>', methods=['GET'])
@api_key_required
@token_required
def get_client_sessions(current_user, client_id):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)

        client_record = ClientRecord.query.get(client_id)
        if not client_record:
            return jsonify({"error": "Client Record not found"}), 404

        sessions = Session.query.filter_by(client_record_id=client_id).paginate(page=page, per_page=per_page)
        sessions_json = [session.to_dict() for session in sessions.items]

        pagination_data = {
            "total_count": sessions.total,
            "page": page,
            "per_page": per_page,
            "total_pages": sessions.pages,
            "prev_page": url_for('client_routes.get_client_sessions', client_id=client_id, page=sessions.prev_num, per_page=per_page) if sessions.has_prev else None,
            "next_page": url_for('client_routes.get_client_sessions', client_id=client_id, page=sessions.next_num, per_page=per_page) if sessions.has_next else None,
        }

        response_data = {
            "sessions": sessions_json,
            "pagination": pagination_data
        }

        return jsonify(response_data), 200
    except exc.SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error retrieving sessions for client {client_id}: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving sessions for client {client_id}: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500


@client_routes.route("/clients/<client_id>/cancel_client_services", methods=["PUT"])
@api_key_required
@token_required
def cancel_client_services(current_user, client_id):
    from app.workers.jobs.practice_better_job import (
        update_client_tag,
        retreive_and_cancel_client_packages,
        retreive_and_cancel_client_sessions
    )

    try:
        client_record = ClientRecord.query.get(client_id)

        client_record.is_active = False
        client_record.related_tags = ["67a0afb6105dfa0e04815cc7"]
        db.session.commit()
        # deactivate_client(client_record.id)
        update_client_tag.apply_async(args=[client_id, "67a0afb6105dfa0e04815cc7"])
        retreive_and_cancel_client_packages.apply_async(args=[client_id])
        retreive_and_cancel_client_sessions.apply_async(args=[client_id])
        return jsonify({"message": "Client packages, forms and sessions will be cancelled shortly!"}), 200
    except exc.SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        return jsonify({"error": f"Internal Server Error --> {e}"}), 500


@client_routes.route("/clients/<client_id>/cancel_client_sessions", methods=["DELETE"])
@api_key_required
@token_required
def cancel_client_sessions(current_user, client_id):
    from app.workers.jobs.practice_better_job import retreive_and_cancel_client_sessions

    try:
        client_record = ClientRecord.query.get(client_id)
        if not client_record:
            return jsonify({"error": "Client Record not found"}), 404

        retreive_and_cancel_client_sessions.apply_async(args=[client_id])

        return jsonify({"message": "Client sessions will be cancelled shortly!"}), 200

    except exc.SQLAlchemyError as e:
        db.session.rollback()
        logger.error(
            f"Database error retrieving sessions for client {client_id}: {str(e)}"
        )
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error in cancelling sessions for client {client_id}: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500


@client_routes.route("/clients/<client_id>/mark-verified", methods=["PUT"])
@api_key_required
@token_required
def mark_client_verified(current_user, client_id):
    from app.services import get_client
    try:
        client_record = ClientRecord.query.get(client_id)
        if not client_record:
            return jsonify({"error": "Client Record not found"}), 404

        client_record.stripe_verification = True
        client_record.marked_verified_at = datetime.utcnow()
        client_record.marked_verified_by_user_id = current_user.id
        db.session.commit()
        return jsonify({"message": "Client Marked Verified Successfully!", "client_record": client_record.to_dict()}), 200

    except Exception as e:
        return jsonify({"error": "Internal Server Error"}), 500

@client_routes.route("/clients/<client_id>/followup-email-status", methods=["PUT"])
@api_key_required
@token_required
def update_followup_email_status(current_user, client_id):
    try:
        client_record = ClientRecord.query.get(client_id)
        if not client_record:
            return jsonify({"error": "Client Record not found"}), 404

        if client_record.followup_email_enabled:
            client_record.followup_email_enabled = False
            client_record.followup_email_disabled_by_user_id = current_user.id
            client_record.followup_email_disabled_at = datetime.utcnow()
        else:
            client_record.followup_email_enabled = True
            client_record.followup_email_disabled_by_user_id = None
            client_record.followup_email_disabled_at = None
        db.session.commit()
        return jsonify({
            "message": f"Follow-up emails {'enabled' if client_record.followup_email_enabled else 'disabled'} successfully.",
            "client_record": client_record.to_dict()
        }), 200
    except Exception as e:
        print(f"Error updating followup email status: {e}")
        return jsonify({"error": "Internal Server Error"}), 500

@client_routes.route("/clients/<client_id>/refresh-client-details", methods=["PUT"])
@api_key_required
@token_required
def update_client_details(current_user, client_id):
    from app.services import get_client
    try:
        client_record = ClientRecord.query.get(client_id)
        if not client_record:
            return jsonify({"error": "Client Record not found"}), 404

        client_details = get_client(client_record.id)

        if client_details:
            sync_client_form_requests_job.apply_async(args=[client_record.id])
            return jsonify({"message": "Profile Refresh Successfully"}), 200
        return jsonify({"warning": "Something Went Wrong With PB, Please try again in few seconds"}), 409

    except Exception as e:
        return jsonify({"error": "Internal Server Error"}), 500
