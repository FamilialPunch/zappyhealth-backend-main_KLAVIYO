import logging
from datetime import datetime
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import exc, or_, desc, asc, func
from app.models import  User, PbSession, VirtualFollowUp
from app.database import db
from app.helpers.login_helper import api_key_required, token_required

vf_report_routes = Blueprint('vf_report_routes', __name__)
logger = logging.getLogger(__name__)

@vf_report_routes.route('/sessions-analytics', methods=['GET'])
@api_key_required
@token_required
def vf_analytics(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        session_date_gte = request.args.get('session_date_gte', '').strip()
        session_date_lte = request.args.get('session_date_lte', '').strip()
        consultant_id = request.args.get('consultant_id')
        session_type = request.args.get("session_type", '').strip()
        download = request.args.get('download', '').strip()
        sort_by = request.args.get('sort_by', 'session_date').strip()
        sort_order = request.args.get('sort_order', 'desc').strip()
        completed = request.args.get('completed')
        order_placed = request.args.get('order_placed')
        has_session_note = request.args.get('has_session_note')
        has_reviewed = request.args.get('has_reviewed')
        # email = request.args.get('email', '').strip()
        session_analytics_query = PbSession.query


        if consultant_id:
            user = User.query.filter_by(pb_consultant_id=consultant_id).first()
            session_analytics_query = session_analytics_query.filter_by(user_id=user.id)

        if session_type:
            session_analytics_query = session_analytics_query.filter_by(session_type=session_type)

        if session_date_gte or session_date_lte:
            try:
                session_date_gte = datetime.strptime(session_date_gte, '%m/%d/%Y') if session_date_gte else None
                session_date_lte = datetime.strptime(session_date_lte, '%m/%d/%Y') if session_date_lte else None

                if session_date_gte and session_date_lte and session_date_gte > session_date_lte:
                    return jsonify({"error": "session_date_gte cannot be after session_date_lte."}), 400

                if session_date_gte and session_date_lte:
                    session_date_gte = session_date_gte.replace(hour=0, minute=0, second=0, microsecond=0)
                    session_date_lte = session_date_lte.replace(hour=23, minute=59, second=59, microsecond=999999)
                    session_analytics_query = session_analytics_query.filter(PbSession.session_date.between(session_date_gte, session_date_lte))

            except ValueError:
                return jsonify({"error": "Invalid date format for session_date_lte. Use MM/DD/YYYY."}), 400

        if completed:
            session_analytics_query = session_analytics_query.join(PbSession.virtual_follow_up).filter(VirtualFollowUp.completed == completed)
        if order_placed:
            session_analytics_query = session_analytics_query.join(PbSession.virtual_follow_up).filter(VirtualFollowUp.order_placed == order_placed)
        if has_session_note:
            session_analytics_query = session_analytics_query.join(PbSession.virtual_follow_up).filter(VirtualFollowUp.has_session_note == has_session_note)
        if has_reviewed:
            session_analytics_query = session_analytics_query.join(PbSession.virtual_follow_up).filter(
                VirtualFollowUp.status == "Reviewed" if has_reviewed == 'true' else VirtualFollowUp.status != "Reviewed")
        # if email:
        #     client_record_id = ClientRecord.query.filter_by(email=email).first().id
        #     if not client_record_id:
        #         return jsonify({"error": "Client Record not found"}), 404
        #     session_analytics_query = session_analytics_query.filter_by(client_record_id=client_record_id)

        total_session_count = session_analytics_query.count()

        session_analytics = session_analytics_query.join(PbSession.virtual_follow_up)
        ai_processed_count = session_analytics.join(PbSession.virtual_follow_up).filter(VirtualFollowUp.ai_processed == True).count()
        completed_count = session_analytics.join(PbSession.virtual_follow_up).filter(VirtualFollowUp.completed == True).count()
        scheduled_orders_count = session_analytics.join(PbSession.virtual_follow_up).filter(VirtualFollowUp.order_date.isnot(None)).count()
        reviewed_count = session_analytics.join(PbSession.virtual_follow_up).filter(VirtualFollowUp.status == "Reviewed").count()
        has_session_note_count = session_analytics.join(PbSession.virtual_follow_up).filter(VirtualFollowUp.has_session_note == True).count()
        order_placed_count = session_analytics.join(PbSession.virtual_follow_up).filter(VirtualFollowUp.order_placed == True).count()

        column = getattr(PbSession, sort_by)
        order_func = desc if sort_order == 'desc' else asc
        session_analytics_query = session_analytics_query.order_by(order_func(column))

        if download == 'true':
            response_data = [record.to_report() for record in session_analytics_query.all()]
            formate_data = []
            for data in response_data:
                formate_data.append({
                    key: 'YES' if value is True else 'NO' if value is False
                    else (f"https://my.practicebetter.io/#/p/clients/{data['client_record_id']}" if key == 'client_record_id' and data['client_record_id'] != None
                        else (f"https://my.practicebetter.io/#/p/clients/{data['client_record_id']}/forms/{data['form_request_id']}" if key == 'form_request_id' and data['form_request_id'] != None
                                else value))
                    for key, value in data.items()
                })
            return jsonify(formate_data), 200
        else:
            session_analytics_paginated = session_analytics_query.paginate(page=page, per_page=per_page)
            vf_analytics_json = [session.to_report() for session in session_analytics_paginated.items]
            pagination_data = {
                "total_count": session_analytics_paginated.total,
                "page": page,
                "per_page": per_page,
                "total_pages": session_analytics_paginated.pages,
                "prev_page": url_for('vf_report_routes.vf_analytics', page=session_analytics_paginated.prev_num, per_page=per_page, _external=True) if session_analytics_paginated.has_prev else None,
                "next_page": url_for('vf_report_routes.vf_analytics', page=session_analytics_paginated.next_num, per_page=per_page, _external=True) if session_analytics_paginated.has_next else None,
            }
            response_data = {
                "pagination": pagination_data,
                "sessions": vf_analytics_json,
                "analytics_data": {
                    'total_sessions_count': total_session_count,
                    'ai_processed_count': ai_processed_count,
                    'completed_count': completed_count,
                    'scheduled_orders_count': scheduled_orders_count,
                    'reviewed_count': reviewed_count,
                    'has_session_note_count': has_session_note_count,
                    'order_placed_count': order_placed_count
                }
            }
        return jsonify(response_data), 200
    except exc.SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": "Database Error", "details": str(e)}), 500
    except Exception as e:
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500
