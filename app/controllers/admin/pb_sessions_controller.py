import logging
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy import exc, or_, desc, asc, and_
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError
from app.models import PbSession, ClientRecord, User, VirtualFollowUp
from app.database import db
from app.helpers.login_helper import api_key_required, token_required

pb_session_routes = Blueprint('pb_session_routes', __name__)
logger = logging.getLogger(__name__)

@pb_session_routes.route('/pb-sessions', methods=['GET'])
@api_key_required
@token_required
def get_form_requests(current_user):
    print(request.args)
    print(request.args)
    logger.info(request.args)
    logger.info(request.args)
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    client_record_id = request.args.get('client_id')
    completed_gte = request.args.get('session_date_gte', '').strip()
    completed_lte = request.args.get('session_date_lte', '').strip()
    upcoming = request.args.get('upcoming', '').strip()
    cancelled = request.args.get('cancelled', '').strip()
    first_name = request.args.get('first_name', '').strip()
    last_name = request.args.get('last_name', '').strip()
    consultant_id = request.args.get('consultant_id')
    email = request.args.get('email', '').strip()
    sort_by = request.args.get('sort_by', 'session_date').strip()
    sort_order = request.args.get('sort_order', 'desc').strip()
    has_form = request.args.get('has_form', '').strip()
    completed = request.args.get('completed', '').strip()
    status = request.args.get('status', '').strip()
    session_type = request.args.get('session_type', '').strip()
    has_pb_invoice = request.args.get('has_pb_invoice', '').strip()
    download = request.args.get('download', '').strip()
    has_order_placed = request.args.get('has_order_placed', '').strip()

    pb_session_query = PbSession.query

    if first_name:
        ids = ClientRecord.query.filter(ClientRecord.first_name.ilike(f'%{first_name}%')).all()
        id_list = [record.id for record in ids]
        if not id_list:
            return jsonify({"pagination": {}, "form_requests": []}), 200
        pb_session_query = pb_session_query.filter(PbSession.client_record_id.in_(id_list))

    if last_name:
        ids = ClientRecord.query.filter(ClientRecord.last_name.ilike(f'%{last_name}%')).all()
        id_list = [record.id for record in ids]
        if not id_list:
            return jsonify({"pagination": {}, "form_requests": []}), 200
        pb_session_query = pb_session_query.filter(PbSession.client_record_id.in_(id_list))

    if email:
        ids = ClientRecord.query.filter(ClientRecord.email.ilike(f'%{email}%')).all()
        id_list = [record.id for record in ids]
        if not id_list:
            return jsonify({"pagination": {}, "form_requests": []}), 200
        pb_session_query = pb_session_query.filter(PbSession.client_record_id.in_(id_list))

    if upcoming:
        pb_session_query = pb_session_query.filter_by(upcoming=upcoming)

    if cancelled == "true":
        pb_session_query = pb_session_query.filter_by(cancelled=True)
    elif cancelled == "false":
        pb_session_query = pb_session_query.filter_by(cancelled=False)

    if session_type:
        pb_session_query = pb_session_query.filter_by(session_type=session_type)

    if client_record_id:
        pb_session_query = pb_session_query.filter_by(client_record_id=client_record_id)

    try:
        completed_gte_date = datetime.strptime(completed_gte, '%m/%d/%Y') if completed_gte else None
        completed_lte_date = datetime.strptime(completed_lte, '%m/%d/%Y') if completed_lte else None
    except ValueError:
        return jsonify({"error": "Invalid date format. Use MM/DD/YYYY."}), 400

    if completed_gte_date and completed_lte_date and completed_gte_date > completed_lte_date:
        return jsonify({"error": "session_date_gte cannot be after session_date_lte."}), 400

    if completed_gte_date and completed_lte_date:
        completed_gte_date = completed_gte_date.replace(hour=0, minute=0, second=0, microsecond=0)
        completed_lte_date = completed_lte_date.replace(hour=23, minute=59, second=59, microsecond=999999)
        pb_session_query = pb_session_query.filter(PbSession.session_date.between(completed_gte_date, completed_lte_date))

    if consultant_id:
        user = User.query.filter_by(pb_consultant_id=consultant_id).first()
        if not user:
            return jsonify({"error": "Consultant not found."}), 404
        pb_session_query = pb_session_query.filter_by(user_id=user.id)

    if completed == 'true':
        pb_session_query = pb_session_query.join(PbSession.virtual_follow_up, isouter=False).filter_by(completed=True)
    elif completed == 'false':
        pb_session_query = pb_session_query.join(PbSession.virtual_follow_up, isouter=True).filter(
            or_(
                VirtualFollowUp.completed.is_(False),
                VirtualFollowUp.completed.is_(None)
            )
        )

    if has_form:
        if has_form == 'true':
            pb_session_query = pb_session_query.join(PbSession.virtual_follow_up, isouter=True).filter(VirtualFollowUp.id.isnot(None))
        else:
            pb_session_query = pb_session_query.join(PbSession.virtual_follow_up, isouter=True).filter(VirtualFollowUp.id.is_(None))

    if has_pb_invoice:
        if has_pb_invoice == 'true':
            pb_session_query = pb_session_query.filter(PbSession.pb_invoice_id.isnot(None))
        else:
            pb_session_query = pb_session_query.filter(PbSession.pb_invoice_id.is_(None))

    if has_order_placed:
        pb_session_query = pb_session_query.filter(PbSession.order_placed == has_order_placed)

    if status:
        pb_session_query = pb_session_query.join(PbSession.virtual_follow_up, isouter=False).filter_by(status=status)

    if sort_by == 'completed':
        column = VirtualFollowUp.completed_at
        pb_session_query = pb_session_query.join(PbSession.virtual_follow_up)
    elif sort_by == 'status':
        column = VirtualFollowUp.status
        pb_session_query = pb_session_query.join(PbSession.virtual_follow_up)
    else:
        column = getattr(PbSession, sort_by)

    order_func = desc if sort_order == 'desc' else asc
    pb_session_query = pb_session_query.order_by(order_func(column))

    if download:
        response_data = [record.to_dict() for record in pb_session_query.all()]
        keys_to_remove = {'id', 'user_id', 'followup', 'time_zone', 'duration'}
        formatted_data = []

        for data in response_data:
            filtered_data = {key: value for key, value in data.items() if key not in keys_to_remove}
            formatted_data.append({
                key: 'YES' if value is True else 'NO' if value is False
                else (f"https://my.practicebetter.io/#/p/clients/{data['client_record_id']}/notes/{data['pb_invoice_id']}" if key == 'pb_invoice_id' and data['pb_invoice_id'] != None
                            else value)
                for key, value in filtered_data.items()
            })
        return jsonify(formatted_data), 200

    try:
        pb_session_paginated = pb_session_query.paginate(page=page, per_page=per_page)
        pb_session_json = [pb_session.to_dict() for pb_session in pb_session_paginated.items]

        pagination_data = {
            "total_count": pb_session_paginated.total,
            "page": page,
            "per_page": per_page,
            "total_pages": pb_session_paginated.pages,
            "prev_page": url_for('pb_session_routes.get_form_requests', page=pb_session_paginated.prev_num, per_page=per_page, _external=True) if pb_session_paginated.has_prev else None,
            "next_page": url_for('pb_session_routes.get_form_requests', page=pb_session_paginated.next_num, per_page=per_page, _external=True) if pb_session_paginated.has_next else None,
        }

        response_data = {
            "pagination": pagination_data,
            "form_requests": pb_session_json
        }
        return jsonify(response_data), 200

    except SQLAlchemyError as e:
        logger.error("Database Error: %s", str(e))
        db.session.rollback()
        return jsonify({"error": "Database Error", "details": str(e)}), 500
    except Exception as e:
        logger.error("Internal Server Error: %s", str(e))
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500
