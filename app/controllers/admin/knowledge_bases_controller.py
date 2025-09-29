import logging
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import or_

from app.database import db
from app.models import KnowledgeBase, Category
from app.helpers.login_helper import token_required, api_key_required

knowledge_base_routes = Blueprint('knowledge_base_routes', __name__)
logger = logging.getLogger(__name__)

@knowledge_base_routes.route('/knowledge-bases/<uuid:knowledge_base_id>', methods=['GET'])
@api_key_required
@token_required
def get_single_knowledge_base(current_user, knowledge_base_id):
    try:
        knowledge_base = KnowledgeBase.query.get(knowledge_base_id)
        if not knowledge_base:
            return jsonify({"error": "Knowledge Base entry not found"}), 404
        return knowledge_base.to_dict(), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@knowledge_base_routes.route('/knowledge-bases', methods=['POST'])
@api_key_required
@token_required
def create_knowledge_base(current_user):
    data = request.get_json()
    try:
        knowledge_base = KnowledgeBase(
            question=data.get('question'),
            answer=data.get('answer'),
            category_id=data.get('category_id'),
            sub_category=""
        )
        db.session.add(knowledge_base)
        db.session.commit()
        return jsonify({"message": "KnowledgeBase created successfully", "knowledge_base": knowledge_base.to_dict()}), 201

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@knowledge_base_routes.route('/knowledge-bases/<uuid:knowledge_base_id>', methods=['PUT'])
@api_key_required
@token_required
def update_knowledge_base(current_user, knowledge_base_id):
    data = request.get_json()
    try:
        knowledge_base = KnowledgeBase.query.get(knowledge_base_id)
        if not knowledge_base:
            return jsonify({"error": "KnowledgeBase entry not found"}), 404
        
        if 'question' in data:
            knowledge_base.question = data.get('question')
        if 'answer' in data:
            knowledge_base.answer = data.get('answer')
        if 'category_id' in data:
            knowledge_base.category_id = data.get('category_id')
        
        db.session.commit()
        return jsonify({"message": "KnowledgeBase updated successfully", "knowledge_base": knowledge_base.to_dict()}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@knowledge_base_routes.route('/knowledge-bases/<uuid:knowledge_base_id>', methods=['DELETE'])
@api_key_required
@token_required
def delete_knowledge_base(current_user, knowledge_base_id):
    try:
        knowledge_base = KnowledgeBase.query.get(knowledge_base_id)
        if not knowledge_base:
            return jsonify({"error": "KnowledgeBase entry not found"}), 404
        
        db.session.delete(knowledge_base)
        db.session.commit()
        return jsonify({"message": "KnowledgeBase entry deleted successfully"}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@knowledge_base_routes.route('/knowledge-bases', methods=['GET'])
@api_key_required
@token_required
def get_knowledge_bases(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        category_id = request.args.get('category_id')
        search_text = request.args.get('search_text', '').strip()
        query = KnowledgeBase.query
        if category_id:
            query = query.filter_by(category_id=category_id)

        if search_text:
            search_text = f"%{search_text}%"
            knowledge_bases = query.filter(
                or_(
                    KnowledgeBase.question.ilike(search_text),
                    KnowledgeBase.answer.ilike(search_text)
                )
            ).paginate(page=page, per_page=per_page)
        else:
            knowledge_bases = query.paginate(page=page, per_page=per_page)

        knowledge_bases_json = [record.to_dict() for record in knowledge_bases.items]

        pagination_data = {
            "total_count": knowledge_bases.total,
            "page": page,
            "per_page": per_page,
            "total_pages": knowledge_bases.pages,
            "prev_page": url_for('knowledge_base_routes.get_knowledge_bases', page=knowledge_bases.prev_num, per_page=per_page) if knowledge_bases.has_prev else None,
            "next_page": url_for('knowledge_base_routes.get_knowledge_bases', page=knowledge_bases.next_num, per_page=per_page) if knowledge_bases.has_next else None,
        }

        response_data = {
            "knowledge_bases": knowledge_bases_json,
            "pagination": pagination_data
        }

        return jsonify(response_data), 200
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error retrieving knowledge bases: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving knowledge bases: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500
