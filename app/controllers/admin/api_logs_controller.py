import logging
from flask import Blueprint, jsonify, request, url_for
from app.database import db
from app.models import ApiLog
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import desc, asc, cast, String

from app.helpers.login_helper import token_required, api_key_required

api_log_routes = Blueprint('api_log_routes', __name__)
logger = logging.getLogger(__name__)

@api_log_routes.route('/api-logs', methods=['GET'])
@api_key_required
@token_required
def get_api_logs(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 25, type=int)
        path_filter = request.args.get('path', '').strip()
        sort_order = request.args.get('sort_order', 'desc').strip()
        sort_by = request.args.get('sort_by', 'created_at').strip()
        # key = request.args.get('key', '').strip()
        tracking_number = request.args.get('tracking_number', '').strip()
        log_type = request.args.get('log_type', '').strip()
        search_term = request.args.get('search_term', '').strip()
        email = request.args.get('email', '').strip()

        api_query = ApiLog.query
        if path_filter:
            api_query = api_query.filter(ApiLog.path.ilike(f'%{path_filter}%'))

        if tracking_number:
            api_query = api_query.filter(ApiLog.request_data.contains({'trackingNumber': tracking_number}))

        if email:
            api_query = api_query.filter(ApiLog.request_data.contains({'Email': email}))

        if search_term:
            api_query = api_query.filter(cast(ApiLog.request_data, String).ilike(f'%{search_term}%'))

        if log_type:
            api_query = api_query.filter_by(log_type = log_type)

        if sort_by == 'created_at':
            if sort_order == 'asc':
                api_query = api_query.order_by(ApiLog.created_at.asc())
            else:
                api_query = api_query.order_by(ApiLog.created_at.desc())
        else:
            api_query = api_query.order_by(ApiLog.created_at.desc())

        column = getattr(ApiLog, sort_by)
        order_func = desc if sort_order == 'desc' else asc
        api_query = api_query.order_by(order_func(column))

        api_logs = api_query.paginate(page=page, per_page=per_page)
        api_logs_json = [api_log.to_dict() for api_log in api_logs.items]

        pagination_data = {
            "total_count": api_logs.total,
            "page": page,
            "per_page": per_page,
            "total_pages": api_logs.pages,
            "prev_page": url_for('api_log_routes.get_api_logs', page=api_logs.prev_num, per_page=per_page) if api_logs.has_prev else None,
            "next_page": url_for('api_log_routes.get_api_logs', page=api_logs.next_num, per_page=per_page) if api_logs.has_next else None,
        }

        response_data = {
            "api_logs": api_logs_json,
            "pagination": pagination_data
        }

        return jsonify(response_data), 200

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error retrieving api logs: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving api logs: {str(e)}")