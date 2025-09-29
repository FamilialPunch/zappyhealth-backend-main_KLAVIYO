import logging
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import desc, asc
from app.database import db
from app.models import Pharmacy
from app.helpers.login_helper import token_required, api_key_required

pharmacy_routes = Blueprint('pharmacy_routes', __name__)
logger = logging.getLogger(__name__)


# GET Pharmacy by ID
@pharmacy_routes.route('/pharmacies/<uuid:pharmacy_id>', methods=['GET'])
@api_key_required
@token_required
def get_pharmacy(current_user, pharmacy_id):
    try:
        pharmacy = Pharmacy.query.get(pharmacy_id)
        if not pharmacy:
            return jsonify({"error": "Pharmacy not found"}), 404
        return pharmacy.to_dict(), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


# GET all Pharmacies (with pagination, search, sorting)
@pharmacy_routes.route('/pharmacies', methods=['GET'])
@api_key_required
@token_required
def get_pharmacies(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        name = request.args.get('name', '').strip()
        sort_by = request.args.get('sort_by', 'created_at').strip()
        sort_order = request.args.get('sort_order', 'desc').strip()

        query = Pharmacy.query

        if name:
            query = query.filter(Pharmacy.name.ilike(f"%{name}%"))

        column = getattr(Pharmacy, sort_by, Pharmacy.created_at)
        order_func = desc if sort_order == 'desc' else asc
        pharmacies = query.order_by(order_func(column)).paginate(page=page, per_page=per_page)

        pharmacies_json = [record.to_dict() for record in pharmacies.items]
        pagination_data = {
            "total_count": pharmacies.total,
            "page": page,
            "per_page": per_page,
            "total_pages": pharmacies.pages,
            "prev_page": url_for('pharmacy_routes.get_pharmacies', page=pharmacies.prev_num, per_page=per_page) if pharmacies.has_prev else None,
            "next_page": url_for('pharmacy_routes.get_pharmacies', page=pharmacies.next_num, per_page=per_page) if pharmacies.has_next else None,
        }

        return jsonify({"pharmacies": pharmacies_json, "pagination": pagination_data}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error retrieving pharmacies: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving pharmacies: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500


# CREATE a new Pharmacy
@pharmacy_routes.route('/pharmacies', methods=['POST'])
@api_key_required
@token_required
def create_pharmacy(current_user):
    data = request.get_json()
    try:
        pharmacy = Pharmacy(
            name=data.get('name'),
            address=data.get('address'),
            description=data.get('description'),
            states=data.get('states')
        )
        db.session.add(pharmacy)
        db.session.commit()
        return jsonify({"message": "Pharmacy created successfully", "pharmacy": pharmacy.to_dict()}), 201
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


# UPDATE an existing Pharmacy
@pharmacy_routes.route('/pharmacies/<uuid:pharmacy_id>', methods=['PUT'])
@api_key_required
@token_required
def update_pharmacy(current_user, pharmacy_id):
    data = request.get_json()
    try:
        pharmacy = Pharmacy.query.get(pharmacy_id)
        if not pharmacy:
            return jsonify({"error": "Pharmacy not found"}), 404

        if 'name' in data:
            pharmacy.name = data['name']
        if 'address' in data:
            pharmacy.address = data['address']
        if 'description' in data:
            pharmacy.description = data['description']
        if 'states' in data:
            pharmacy.states = data['states']
        if 'is_active' in data:
            pharmacy.is_active = data['is_active']

        db.session.commit()
        return jsonify({"message": "Pharmacy updated successfully", "pharmacy": pharmacy.to_dict()}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


# DELETE Pharmacy
@pharmacy_routes.route('/pharmacies/<uuid:pharmacy_id>', methods=['DELETE'])
@api_key_required
@token_required
def delete_pharmacy(current_user, pharmacy_id):
    try:
        pharmacy = Pharmacy.query.get(pharmacy_id)
        if not pharmacy:
            return jsonify({"error": "Pharmacy not found"}), 404

        db.session.delete(pharmacy)
        db.session.commit()
        return jsonify({"message": "Pharmacy deleted successfully"}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500