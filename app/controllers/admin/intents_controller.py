import logging
from flask import Blueprint, jsonify, request, url_for
from app.database import db
from datetime import datetime
from app.models import Intent
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import or_

from app.helpers.login_helper import token_required, api_key_required

intent_routes = Blueprint('intent_routes', __name__)
logger = logging.getLogger(__name__)

@intent_routes.route('/intents/<uuid:intent_id>', methods=['GET'])
@api_key_required
@token_required
def get_single_intents(current_user, intent_id):
    try:
        intent = Intent.query.get(intent_id)
        return intent.to_dict(), 200
    except Exception as e:
        logger.error(f"Error retrieving intent: {str(e)}")
        return jsonify({"error": "Error retrieving intent: {str(e)}"}), 500

@intent_routes.route('/intents/<uuid:intent_id>', methods=['DELETE'])
@api_key_required
@token_required
def delete_intent(current_user, intent_id):
    try:
        intent = Intent.query.get(intent_id)
        if not intent:
            return jsonify({"error": "Intent not found"}), 404
        
        db.session.delete(intent)
        db.session.commit()
        return jsonify({"message": "Intent deleted successfully"}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@intent_routes.route('/intents/<uuid:intent_id>', methods=['PUT'])
@api_key_required
@token_required
def update_intent(current_user, intent_id):
    data = request.get_json()
    try:
        intent = Intent.query.get(intent_id)
        if not intent:
            return jsonify({"error": "Intent not found"}), 404
        if 'question' in data:
            intent.question = data.get('question')
        if 'category_id' in data:
            intent.category_id = data.get('category_id')
        
        db.session.commit()
        return jsonify({"message": "Intent updated successfully", "intent": intent.to_dict()}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@intent_routes.route('/intents', methods=['POST'])
@api_key_required
@token_required
def create_intent(current_user):
    data = request.get_json()

    try:
        intent = Intent(
        	question=data.get('question'),
        	category_id=data.get('category_id')
        )

        db.session.add(intent)
        db.session.commit()
        return jsonify({"message": "Intent created successfully", "intent": intent.to_dict()}), 201

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@intent_routes.route('/intents', methods=['GET'])
@api_key_required
@token_required
def get_intents(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        category_id = request.args.get('category_id')
        search_text = request.args.get('search_text', '').strip()

        query = Intent.query

        if category_id:
            query = query.filter_by(category_id=category_id)

        if search_text:
            intents = query.filter(Intent.question.ilike(f'%{search_text}%')
                ).paginate(page=page, per_page=per_page)
        else:
            intents = query.paginate(page=page, per_page=per_page)

        intents_json = [record.to_dict() for record in intents.items]

        pagination_data = {
            "total_count": intents.total,
            "page": page,
            "per_page": per_page,
            "total_pages": intents.pages,
            "prev_page": url_for('intent_routes.get_intents', page=intents.prev_num, per_page=per_page) if intents.has_prev else None,
            "next_page": url_for('intent_routes.get_intents', page=intents.next_num, per_page=per_page) if intents.has_next else None,
        }

        response_data = {
            "intents": intents_json,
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