import logging
from flask import Blueprint, jsonify, request, url_for
from app.database import db
from datetime import datetime
from app.models import Blacklist
from sqlalchemy.exc import SQLAlchemyError
from app.helpers.login_helper import token_required, api_key_required

blacklist_routes = Blueprint('blacklist_routes', __name__)
logger = logging.getLogger(__name__)

@blacklist_routes.route('/blacklists/<uuid:blacklist_id>', methods=['GET'])
@api_key_required
@token_required
def get_single_blacklist(current_user, blacklist_id):
    try:
        blacklist = Blacklist.query.get(blacklist_id)
        if not blacklist:
            return jsonify({"error": "Blacklist entry not found"}), 404
        return blacklist.to_dict(), 200
    except Exception as e:
        logger.error(f"Error retrieving blacklist entry: {str(e)}")
        return jsonify({"error": "Error retrieving blacklist entry"}), 500

@blacklist_routes.route('/blacklists/<uuid:blacklist_id>', methods=['DELETE'])
@api_key_required
@token_required
def delete_blacklist(current_user, blacklist_id):
    try:
        blacklist = Blacklist.query.get(blacklist_id)
        if not blacklist:
            return jsonify({"error": "Blacklist entry not found"}), 404
        
        db.session.delete(blacklist)
        db.session.commit()
        return jsonify({"message": "Blacklist entry deleted successfully"}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@blacklist_routes.route('/blacklists/<uuid:blacklist_id>', methods=['PUT'])
@api_key_required
@token_required
def update_blacklist(current_user, blacklist_id):
    data = request.get_json()
    try:
        blacklist = Blacklist.query.get(blacklist_id)
        if not blacklist:
            return jsonify({"error": "Blacklist entry not found"}), 404

        if 'value' in data:
            blacklist.value = data.get('value')
        if 'category' in data:
            blacklist.category = data.get('category')
        if 'address' in data:
            blacklist.address = data.get('address')
        if 'description' in data:
            blacklist.description = data.get('description')
        
        db.session.commit()
        return jsonify({"message": "Blacklist entry updated successfully", "blacklist": blacklist.to_dict()}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@blacklist_routes.route('/blacklists', methods=['POST'])
@api_key_required
@token_required
def create_blacklist(current_user):
    data = request.get_json()
    try:
        blacklist = Blacklist(
            value=data.get('value'),
            category=data.get('category'),
            address=data.get('address'),
            description=data.get('description')
        )
        db.session.add(blacklist)
        db.session.commit()
        return jsonify({"message": "Blacklist entry created successfully", "blacklist": blacklist.to_dict()}), 201
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@blacklist_routes.route('/blacklists', methods=['GET'])
@api_key_required
@token_required
def get_blacklists(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        category = request.args.get('category')
        search_text = request.args.get('search_text', '').strip()

        query = Blacklist.query

        if category:
            query = query.filter_by(category=category)

        if search_text:
            blacklists = query.filter(Blacklist.value.ilike(f'%{search_text}%'))
        else:
            blacklists = query

        paginated_blacklists = blacklists.paginate(page=page, per_page=per_page)
        blacklists_json = [record.to_dict() for record in paginated_blacklists.items]

        pagination_data = {
            "total_count": paginated_blacklists.total,
            "page": page,
            "per_page": per_page,
            "total_pages": paginated_blacklists.pages,
            "prev_page": url_for('blacklist_routes.get_blacklists', page=paginated_blacklists.prev_num, per_page=per_page) if paginated_blacklists.has_prev else None,
            "next_page": url_for('blacklist_routes.get_blacklists', page=paginated_blacklists.next_num, per_page=per_page) if paginated_blacklists.has_next else None,
        }

        response_data = {
            "blacklists": blacklists_json,
            "pagination": pagination_data
        }

        return jsonify(response_data), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error retrieving blacklists: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving blacklists: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500
