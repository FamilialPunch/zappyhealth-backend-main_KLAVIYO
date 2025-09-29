import logging
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy import exc
from datetime import datetime
import bcrypt
from sqlalchemy.exc import SQLAlchemyError
from app.helpers.error_handler_helper import pydantic_validattion_handler
from pydantic import ValidationError

from app.models import CheckIn, ClientRecord
from app.schemas import CheckInSchema
from app.database import db
from app.helpers.login_helper import api_key_required, token_required
from app.helpers.users_helper import find_user

check_in_routes = Blueprint('check_in_routes', __name__)
logger = logging.getLogger(__name__)

@check_in_routes.route('/check-ins', methods=['GET'])
@api_key_required
@token_required
def get_check_ins(current_user):
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    client_record_id = request.args.get('client_id')
    email = request.args.get('email', '').strip()
    start_date = request.args.get('start_date', '').strip()
    end_date = request.args.get('end_date', '').strip()
    check_in_query = CheckIn.query

    if client_record_id:
        check_in_query = check_in_query.filter_by(client_record_id=client_record_id)

    if email:
        client_record = ClientRecord.query.filter_by(email=email).first()
        if client_record:
            check_in_query = check_in_query.filter_by(client_record_id=client_record.id)
        else:
            return jsonify({"error": "No client record found with email!"}), 404

    if start_date and end_date:
        try:
            start_date = datetime.strptime(start_date, '%m/%d/%Y').date()
            end_date = datetime.strptime(end_date, '%m/%d/%Y').date()
            if start_date > end_date:
                return jsonify({"error": "Start date cannot be after end date."}), 400
            check_in_query = check_in_query.filter(CheckIn.date.between(start_date, end_date))
        except ValueError:
            return jsonify({"error": "Invalid date format. Use MM/DD/YYYY-MM/DD/YYYY."}), 400

    check_in_query = check_in_query.order_by(CheckIn.date.desc())

    try:
        check_in_paginated = check_in_query.paginate(page=page, per_page=per_page)
        checkin_json = [checkin.to_dict() for checkin in check_in_paginated.items]

        pagination_data = {
            "total_count": check_in_paginated.total,
            "page": page,
            "per_page": per_page,
            "total_pages": check_in_paginated.pages,
            "prev_page": url_for('check_in_routes.get_check_ins', page=check_in_paginated.prev_num, per_page=per_page, _external=True) if check_in_paginated.has_prev else None,
            "next_page": url_for('check_in_routes.get_check_ins', page=check_in_paginated.next_num, per_page=per_page, _external=True) if check_in_paginated.has_next else None,
        }
        response_data = {
            "pagination": pagination_data,
            "check_ins": checkin_json
        }
        return jsonify(response_data), 200
    except exc.SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": "Database Error", "details": str(e)}), 500
    except Exception as e:
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500


@check_in_routes.route('/check-ins', methods=['POST'])
@api_key_required
@token_required
def create_check_in(current_user):
    data = request.get_json()
    client_record_id = data.get('client_record_id', '')
    if not data:
        return jsonify({"error": "Body payload is missing"}), 404

    client = ClientRecord.query.filter_by(id=client_record_id).first()

    if not client:
        return jsonify({"error": "Client Record not found"}), 404

    try:
        check_in_data = CheckInSchema(**data)

        check_in = CheckIn(
            client_record_id=client.id,
            date=check_in_data.date,
            weight=check_in_data.weight,
            satisfaction=check_in_data.satisfaction,
            medication=check_in_data.medication,
            last_vial_used=check_in_data.last_vial_used
        )
        db.session.add(check_in)
        db.session.commit()
        return jsonify({"message": "Check-in created successfully", "check_in": check_in.to_dict()}), 201

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

    except ValidationError as ve:
        return pydantic_validattion_handler(ve)

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {str(e)}"}), 500

@check_in_routes.route('/check-ins/<uuid:check_in_id>', methods=['PUT'])
@api_key_required
@token_required
def update_check_in(current_user, check_in_id):
    data = request.get_json()

    if not data:
        return jsonify({"error": "Body payload is missing"}), 404

    try:
        check_in = CheckIn.query.get(check_in_id)
        if check_in:
            if 'date' in data:
                check_in.date = datetime.strptime(data.get('date'), '%m/%d/%Y')
            if 'weight' in data:
                check_in.weight = data.get('weight')
            if 'satisfaction' in data:
                check_in.satisfaction = data.get('satisfaction')
            if 'medication' in data:
                check_in.medication = data.get('medication')
            if 'last_vial_used' in data:
                check_in.last_vial_used = data.get('last_vial_used')
            if 'adjusted_dose' in data:
                check_in.adjusted_dose = data.get('adjusted_dose')
            if 'adjusted_units' in data:
                check_in.adjusted_units = data.get('adjusted_units')

            db.session.commit()
            return jsonify({"message": "Check-in updated successfully", "check_in": check_in.to_dict()}), 200
        else:
            return jsonify({"message": f"No Check-in record found"})

    except Exception as e:
        return jsonify({"error": f"An unexpected error occurred {e}"})
