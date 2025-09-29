import logging
from datetime import datetime
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import exc, or_, desc, asc, func
from app.models import FormRequest, PbInvoice, User
from app.database import db
from app.helpers.login_helper import api_key_required, token_required

ic_report_routes = Blueprint('ic_report_routes', __name__)
logger = logging.getLogger(__name__)

@ic_report_routes.route('/ic-analytics', methods=['GET'])
@api_key_required
@token_required
def ic_analytics(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        reviewed_at_gte = request.args.get('reviewed_at_gte', '').strip()
        reviewed_at_lte = request.args.get('reviewed_at_lte', '').strip()
        consultant_id = request.args.get('consultant_id')
        download = request.args.get('download', '').strip()
        completed = request.args.get('completed')
        has_package = request.args.get('has_package')
        has_sessions = request.args.get('has_sessions')
        has_order = request.args.get('has_order')
        has_pp = request.args.get('has_pp')
        invoice_status = request.args.get('invoice_status')
        has_order_note = request.args.get('has_order_note')
        # email = request.args.get('email', '').strip()
        sort_by = request.args.get('sort_by', 'created_at').strip()
        sort_order = request.args.get('sort_order', 'desc').strip()
        ic_analytics_query = FormRequest.query


        if consultant_id:
            user = User.query.filter_by(pb_consultant_id=consultant_id).first()
            ic_analytics_query = ic_analytics_query.filter_by(user_id=user.id)

        if reviewed_at_gte or reviewed_at_lte:
            try:
                reviewed_at_gte = datetime.strptime(reviewed_at_gte, '%m/%d/%Y') if reviewed_at_gte else None
                reviewed_at_lte = datetime.strptime(reviewed_at_lte, '%m/%d/%Y') if reviewed_at_lte else None

                if reviewed_at_gte and reviewed_at_lte and reviewed_at_gte > reviewed_at_lte:
                    return jsonify({"error": "reviewed_at_gte cannot be after reviewed_at_lte."}), 400

                if reviewed_at_gte and reviewed_at_lte:
                    reviewed_at_gte = reviewed_at_gte.replace(hour=0, minute=0, second=0, microsecond=0)
                    reviewed_at_lte = reviewed_at_lte.replace(hour=23, minute=59, second=59, microsecond=999999)
                    ic_analytics_query = ic_analytics_query.filter(FormRequest.reviewed_at.between(reviewed_at_gte, reviewed_at_lte))

            except ValueError:
                return jsonify({"error": "Invalid date format for reviewed_at_lte. Use MM/DD/YYYY."}), 400
        # if email:
        #     client_record_id = ClientRecord.query.filter_by(email=email).first().id
        #     if not client_record_id:
        #         return jsonify({"error": "Client Record not found"}), 404
        #     ic_analytics_query = ic_analytics_query.filter_by(client_record_id=client_record_id)

        if has_pp:
            ic_analytics_query = ic_analytics_query.filter_by(has_pp=has_pp)
        if completed:
            ic_analytics_query = ic_analytics_query.filter_by(completed=completed)
        if has_package:
            ic_analytics_query = ic_analytics_query.filter_by(has_package=has_package)
        if has_sessions:
            ic_analytics_query = ic_analytics_query.filter_by(has_sessions=has_sessions)
        if has_order:
            ic_analytics_query = ic_analytics_query.filter_by(has_order=has_order)
        if has_order_note:
            ic_analytics_query = ic_analytics_query.filter_by(has_order_note=has_order_note)
        if invoice_status:
            ic_analytics_query = ic_analytics_query.join(FormRequest.pb_invoice).filter(PbInvoice.status == invoice_status)


        total_ics_count = ic_analytics_query.count()
        ai_processed_count = ic_analytics_query.filter(FormRequest.ai_processed == True).count()
        completed_count = ic_analytics_query.filter(FormRequest.completed==True).count()
        has_invoice_count = ic_analytics_query.join(FormRequest.pb_invoice).count()
        has_invoice_paid_count = ic_analytics_query.join(FormRequest.pb_invoice).filter(PbInvoice.status == 'paid').count()
        has_package_count = ic_analytics_query.filter(FormRequest.has_package==True).count()
        has_pp_count = ic_analytics_query.filter(FormRequest.has_pp==True).count()
        has_sessions_count = ic_analytics_query.filter(FormRequest.has_sessions==True).count()
        has_order_count = ic_analytics_query.filter(FormRequest.has_order==True).count()
        has_reviewed = ic_analytics_query.filter(FormRequest.status=="Reviewed").count()
        has_session_note_count = ic_analytics_query.filter(FormRequest.has_session_note==True).count()
        has_order_note_count = ic_analytics_query.filter(FormRequest.has_order_note==True).count()

        column = getattr(FormRequest, sort_by)
        order_func = desc if sort_order == 'desc' else asc
        ic_analytics_query = ic_analytics_query.order_by(order_func(column))

        if download == 'true':
            response_data = [record.to_report() for record in ic_analytics_query.all()]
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
            ic_analytics_paginated = ic_analytics_query.paginate(page=page, per_page=per_page)
            ic_analytics_json = [ic.to_report() for ic in ic_analytics_paginated.items]
            pagination_data = {
                "total_count": ic_analytics_paginated.total,
                "page": page,
                "per_page": per_page,
                "total_pages": ic_analytics_paginated.pages,
                "prev_page": url_for('ic_report_routes.ic_analytics', page=ic_analytics_paginated.prev_num, per_page=per_page, _external=True) if ic_analytics_paginated.has_prev else None,
                "next_page": url_for('ic_report_routes.ic_analytics', page=ic_analytics_paginated.next_num, per_page=per_page, _external=True) if ic_analytics_paginated.has_next else None,
            }
            response_data = {
                "pagination": pagination_data,
                "ics": ic_analytics_json,
                "analytics_data": {
                    'total_ics_count': total_ics_count,
                    'ai_processed_count': ai_processed_count,
                    'completed_count': completed_count,
                    'has_invoice_count': has_invoice_count,
                    'has_invoice_paid_count': has_invoice_paid_count,
                    'has_package_count': has_package_count,
                    'has_pp_count': has_pp_count,
                    'has_sessions_count': has_sessions_count,
                    'has_order_count': has_order_count,
                    'has_reviewed': has_reviewed,
                    'has_session_note_count': has_session_note_count,
                    'has_order_note_count': has_order_note_count,

                }
            }
        return jsonify(response_data), 200
    except exc.SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": "Database Error", "details": str(e)}), 500
    except Exception as e:
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500
