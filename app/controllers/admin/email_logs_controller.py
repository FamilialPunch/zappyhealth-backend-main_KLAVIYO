import logging
from flask import Blueprint, jsonify, request, url_for
from app.database import db
from app.models import EmailLog, ClientRecord
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import desc, asc, func

from app.helpers.login_helper import token_required, api_key_required

email_log_routes = Blueprint('email_log_routes', __name__)
logger = logging.getLogger(__name__)

@email_log_routes.route('/email-logs', methods=['GET'])
@api_key_required
@token_required
def get_email_logs(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        client_record_id = request.args.get('client_record_id')
        log_name = request.args.get('name', '').strip()
        status = request.args.get('status', '').strip()
        sort_by = request.args.get('sort_by', 'created_at').strip()
        sort_order = request.args.get('sort_order', 'desc').strip()
        first_name = request.args.get('first_name', '').strip()
        last_name = request.args.get('last_name', '').strip()
        query = EmailLog.query.join(ClientRecord)

        if first_name:
            query = query.filter(ClientRecord.first_name.ilike(f"%{first_name}%"))

        if last_name:
            query = query.filter(ClientRecord.last_name.ilike(f"%{last_name}%"))

        if client_record_id:
            query = query.filter(EmailLog.client_record_id==client_record_id)

        if log_name:
            query = query.filter(EmailLog.name.ilike(f"%{log_name}%"))

        if status:
            query = query.filter(EmailLog.status.ilike(f"%{status}%"))

        column = getattr(EmailLog, sort_by)
        order_func = desc if sort_order == 'desc' else asc
        email_logs = query.order_by(order_func(column)).paginate(page=page, per_page=per_page)
        email_logs_json = [record.to_dict() for record in email_logs.items]

        pagination_data = {
            "total_count": email_logs.total,
            "page": page,
            "per_page": per_page,
            "total_pages": email_logs.pages,
            "prev_page": url_for('email_log_routes.get_email_logs', page=email_logs.prev_num, per_page=per_page) if email_logs.has_prev else None,
            "next_page": url_for('email_log_routes.get_email_logs', page=email_logs.next_num, per_page=per_page) if email_logs.has_next else None,
        }

        response_data = {
            "email_logs": email_logs_json,
            "pagination": pagination_data
        }

        return jsonify(response_data), 200
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error retrieving email logs: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving email logs: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500
