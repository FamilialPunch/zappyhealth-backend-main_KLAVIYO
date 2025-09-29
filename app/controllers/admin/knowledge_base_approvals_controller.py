import logging
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import or_

from app.database import db
from app.models import KnowledgeBaseApproval, Category
from app.helpers.login_helper import token_required, api_key_required

knowledge_base_approval_routes = Blueprint('knowledge_base_approval_routes', __name__)
logger = logging.getLogger(__name__)

@knowledge_base_approval_routes.route('/knowledge-base-approvals/<uuid:knowledge_base_approval_id>', methods=['GET'])
@api_key_required
@token_required
def get_knowledge_base_approval(current_user, knowledge_base_approval_id):
    try:
        knowledge_base_approval = KnowledgeBaseApproval.query.get(knowledge_base_approval_id)
        if not knowledge_base_approval:
            return jsonify({"error": "Knowledge Base Approval entry not found"}), 404
        return knowledge_base_approval.to_dict(), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@knowledge_base_approval_routes.route('/knowledge-base-approvals', methods=['POST'])
@api_key_required
@token_required
def create_knowledge_base_approval(current_user):
    data = request.get_json()
    try:
        knowledge_base_approval = KnowledgeBaseApproval(
            question=data.get('question'),
            answer=data.get('answer'),
            approved=data.get('approved', False),  # Default to False if not provided
            category_id=data.get('category_id')
        )
        db.session.add(knowledge_base_approval)
        db.session.commit()
        return jsonify({"message": "KnowledgeBaseApproval entry created successfully", "knowledge_base_approval": knowledge_base_approval.to_dict()}), 201

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@knowledge_base_approval_routes.route('/knowledge-base-approvals/<uuid:knowledge_base_approval_id>', methods=['PUT'])
@api_key_required
@token_required
def update_knowledge_base_approval(current_user, knowledge_base_approval_id):
    data = request.get_json()
    try:
        knowledge_base_approval = KnowledgeBaseApproval.query.get(knowledge_base_approval_id)
        if not knowledge_base_approval:
            return jsonify({"error": "KnowledgeBaseApproval entry not found"}), 404
        
        if 'question' in data:
            knowledge_base_approval.question = data.get('question')
        if 'answer' in data:
            knowledge_base_approval.answer = data.get('answer')
        if 'approved' in data:
            knowledge_base_approval.approved = data.get('approved')
        if 'category_id' in data:
            knowledge_base_approval.category_id = data.get('category_id')
        
        db.session.commit()
        return jsonify({"message": "KnowledgeBaseApproval entry updated successfully", "knowledge_base_approval": knowledge_base_approval.to_dict()}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@knowledge_base_approval_routes.route('/knowledge-base-approvals/<uuid:knowledge_base_approval_id>', methods=['DELETE'])
@api_key_required
@token_required
def delete_knowledge_base_approval(current_user, knowledge_base_approval_id):
    try:
        knowledge_base_approval = KnowledgeBaseApproval.query.get(knowledge_base_approval_id)
        if not knowledge_base_approval:
            return jsonify({"error": "KnowledgeBaseApproval entry not found"}), 404
        
        db.session.delete(knowledge_base_approval)
        db.session.commit()
        return jsonify({"message": "KnowledgeBaseApproval entry deleted successfully"}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@knowledge_base_approval_routes.route('/knowledge-base-approvals', methods=['GET'])
@api_key_required
@token_required
def get_knowledge_base_approvals(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        category_id = request.args.get('category_id')
        search_text = request.args.get('search_text', '').strip()

        query = KnowledgeBaseApproval.query

        if category_id is not None:
            query = query.filter_by(category_id=category_id)

        if search_text:
            search_text = f"%{search_text}%"
            knowledge_base_approvals = query.filter(
                or_(
                    KnowledgeBaseApproval.question.ilike(search_text),
                    KnowledgeBaseApproval.answer.ilike(search_text)
                )
            ).paginate(page=page, per_page=per_page)
        else:
            knowledge_base_approvals = query.paginate(page=page, per_page=per_page)

        knowledge_base_approvals_json = [record.to_dict() for record in knowledge_base_approvals.items]

        pagination_data = {
            "total_count": knowledge_base_approvals.total,
            "page": page,
            "per_page": per_page,
            "total_pages": knowledge_base_approvals.pages,
            "prev_page": url_for('knowledge_base_approval_routes.get_knowledge_base_approvals', page=knowledge_base_approvals.prev_num, per_page=per_page) if knowledge_base_approvals.has_prev else None,
            "next_page": url_for('knowledge_base_approval_routes.get_knowledge_base_approvals', page=knowledge_base_approvals.next_num, per_page=per_page) if knowledge_base_approvals.has_next else None,
        }

        response_data = {
            "knowledge_base_approvals": knowledge_base_approvals_json,
            "pagination": pagination_data
        }

        return jsonify(response_data), 200
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error retrieving knowledge base approvals: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving knowledge base approvals: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500
