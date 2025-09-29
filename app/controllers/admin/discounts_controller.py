import logging
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from werkzeug.exceptions import BadRequest
from sqlalchemy import or_
from app.database import db
from app.models import Discount
from sqlalchemy import  desc, asc
from app.helpers.login_helper import token_required, api_key_required

discount_routes = Blueprint('discount_routes', __name__)
logger = logging.getLogger(__name__)

# GET Discount by ID
@discount_routes.route('/discounts/<uuid:discount_id>', methods=['GET'])
@api_key_required
@token_required
def get_discount(current_user, discount_id):
    try:
        discount = Discount.query.get(discount_id)
        if not discount:
            return jsonify({"error": "Discount entry not found"}), 404
        return discount.to_dict(), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

# CREATE a new Discount
@discount_routes.route('/discounts', methods=['POST'])
@api_key_required
@token_required
def create_discount(current_user):
    data = request.get_json()
    code = data.get('code').strip()
    existing_discount = Discount.query.filter_by(code=code).first()
    if existing_discount:
        return jsonify({"error": "A discount with this code already exists"}), 409

    try:
        discount = Discount(
            name=data.get('name').strip(),
            code=code,
            description=data.get('description'),
            amount=data.get('amount'),
            percentage=data.get('percentage'),
            status=data.get('status', True)
        )
        db.session.add(discount)
        db.session.commit()
        return jsonify({"message": "Discount entry created successfully", "discount": discount.to_dict()}), 201
    except BadRequest as e:
        return jsonify({"error": str(e)}), 400
    except IntegrityError as e:
        db.session.rollback()
        return jsonify({"error": "Database integrity error: Duplicate entry or constraint violation"}), 409
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": "Database error", "details": str(e)}), 500
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Unexpected error", "details": str(e)}), 500

# UPDATE an existing Discount by ID
@discount_routes.route('/discounts/<uuid:discount_id>', methods=['PUT'])
@api_key_required
@token_required
def update_discount(current_user, discount_id):
    data = request.get_json()
    try:
        discount = Discount.query.get(discount_id)
        if not discount:
            return jsonify({"error": "Discount entry not found"}), 404

        code = data.get('code').strip()
        existing_discount = Discount.query.filter_by(code=code).first()
        if existing_discount:
            return jsonify({"error": "A discount with this code already exists"}), 409

        
        if 'name' in data:
            discount.name = data.get('name').strip()
        if 'code' in data:
            discount.code = code
        if 'description' in data:
            discount.description = data.get('description')
        if 'amount' in data:
            discount.amount = data.get('amount')
        if 'percentage' in data:
            discount.percentage = data.get('percentage')
        if 'status' in data:
            discount.status = data.get('status')

        db.session.commit()
        return jsonify({"message": "Discount entry updated successfully", "discount": discount.to_dict()}), 200
    except BadRequest as e:
        return jsonify({"error": str(e)}), 400
    except IntegrityError as e:
        db.session.rollback()
        return jsonify({"error": "Database integrity error: Duplicate entry or constraint violation"}), 409
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": "Database error", "details": str(e)}), 500
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Unexpected error", "details": str(e)}), 500

# DELETE Discount by ID
@discount_routes.route('/discounts/<uuid:discount_id>', methods=['DELETE'])
@api_key_required
@token_required
def delete_discount(current_user, discount_id):
    try:
        discount = Discount.query.get(discount_id)
        if not discount:
            return jsonify({"error": "Discount entry not found"}), 404
        
        db.session.delete(discount)
        db.session.commit()
        return jsonify({"message": "Discount entry deleted successfully"}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

# GET multiple Discounts with Pagination and Search
@discount_routes.route('/discounts', methods=['GET'])
@api_key_required
@token_required
def get_discounts(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        name = request.args.get('name', '').strip()
        code = request.args.get('code', '').strip()
        description = request.args.get('description', '').strip()
        status = request.args.get('status', None)
        amount = request.args.get('amount', '').strip()
        sort_by = request.args.get('sort_by', 'created_at').strip()
        sort_order = request.args.get('sort_order', 'desc').strip()
        query = Discount.query

        if name:
            query = query.filter(Discount.name.ilike(f"%{name}%"))
        if code:
            query = query.filter(Discount.code.ilike(f"%{code}%"))
        if description:
            query = query.filter(Discount.description.ilike(f"%{description}%"))
        if status == 'true':
            query =  query.filter(Discount.status == status)
        elif status == 'false':
            query =  query.filter(Discount.status == status)
        if amount and amount != '':
            query = query.filter(Discount.amount == int(amount))

        column = getattr(Discount, sort_by)
        disct_func = desc if sort_order == 'desc' else asc

        discounts_paginated = query.order_by(disct_func(column)).paginate(page=page, per_page=per_page, error_out=False)
        discounts_json = [discount.to_dict() for discount in discounts_paginated.items]

        pagination_data = {
            "total_count": discounts_paginated.total,
            "page": page,
            "per_page": per_page,
            "total_pages": discounts_paginated.pages,
            "prev_page": url_for('discount_routes.get_discounts', page=discounts_paginated.prev_num, per_page=per_page) if discounts_paginated.has_prev else None,
            "next_page": url_for('discount_routes.get_discounts', page=discounts_paginated.next_num, per_page=per_page) if discounts_paginated.has_next else None,
        }

        response_data = {
            "discounts": discounts_json,
            "pagination": pagination_data
        }

        return jsonify(response_data), 200
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error retrieving discounts: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving discounts: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500
