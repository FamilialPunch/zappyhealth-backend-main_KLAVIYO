import logging
from flask import Blueprint, jsonify, request, url_for
from app.database import db
from datetime import datetime
from app.models import SmsLog, ClientRecord
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import or_, desc, asc, func

from app.helpers.login_helper import token_required, api_key_required

sms_log_routes = Blueprint('sms_log_routes', __name__)
logger = logging.getLogger(__name__)

@sms_log_routes.route('/sms-logs', methods=['GET'])
@api_key_required
@token_required
def get_sms_logs(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        client_record_id = request.args.get('client_record_id', '').strip()
        to_number = request.args.get('to_number', '').strip()
        from_number = request.args.get('from_number', '').strip()
        status = request.args.get('status', '').strip()
        sort_by = request.args.get('sort_by', 'created_at').strip()
        sort_order = request.args.get('sort_order', 'desc').strip()
        first_name = request.args.get('first_name', '').strip()
        last_name = request.args.get('last_name', '').strip()
        message = request.args.get('message', '').strip()
        query = SmsLog.query.join(ClientRecord)

        if first_name:
            query = query.filter(ClientRecord.first_name.ilike(f"%{first_name}%"))

        if last_name:
            query = query.filter(ClientRecord.last_name.ilike(f"%{last_name}%"))

        if message:
            query = query.filter(SmsLog.message.ilike(f"%{message}%"))

        if client_record_id:
            query = query.filter(SmsLog.client_record_id==client_record_id)

        if to_number:
            query = query.filter(SmsLog.to_number.ilike(f"%{to_number}%"))

        if from_number:
            query = query.filter(SmsLog.to_number.ilike(f"%{from_number}%"))

        if status:
            query = query.filter(SmsLog.status.ilike(f"%{status}%"))

        column = getattr(SmsLog, sort_by)
        order_func = desc if sort_order == 'desc' else asc
        sms_logs = query.order_by(order_func(column)).paginate(page=page, per_page=per_page)
        sms_logs_json = [record.to_dict() for record in sms_logs.items]

        pagination_data = {
            "total_count": sms_logs.total,
            "page": page,
            "per_page": per_page,
            "total_pages": sms_logs.pages,
            "prev_page": url_for('sms_log_routes.get_sms_logs', page=sms_logs.prev_num, per_page=per_page) if sms_logs.has_prev else None,
            "next_page": url_for('sms_log_routes.get_sms_logs', page=sms_logs.next_num, per_page=per_page) if sms_logs.has_next else None,
        }

        response_data = {
            "sms_logs": sms_logs_json,
            "pagination": pagination_data
        }

        return jsonify(response_data), 200
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error retrieving clients: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving clients: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500