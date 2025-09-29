import logging
from flask import Blueprint, jsonify, request, url_for
from app.database import db
from datetime import datetime
from app.models import AiPrompt, PR_FORMS
from sqlalchemy.exc import SQLAlchemyError
from app.helpers.login_helper import token_required, api_key_required

ai_prompt_routes = Blueprint('ai_prompt_routes', __name__)
logger = logging.getLogger(__name__)

@ai_prompt_routes.route('/ai-prompts/pb-forms', methods=['GET'])
@api_key_required
@token_required
def get_ai_forms(current_user):
    forms_data = {}
    for index, (key, value) in enumerate(PR_FORMS.items()):
        forms_data[value.get("original_name", "")] = key
    return jsonify(forms_data), 200


@ai_prompt_routes.route('/ai-prompts', methods=['POST'])
@api_key_required
@token_required
def create_ai_prompt(current_user):
    try:
        data = request.get_json()
        if not data or not data.get('name') or not data.get('prompt'):
            return jsonify({"error": "Missing required fields: 'name' and 'prompt' are required"}), 400

        new_prompt = AiPrompt(
            name=data['name'],
            prompt=data['prompt'],
            model=data.get('model'),
            pb_form_id=data.get('pb_form_id')
        )
        db.session.add(new_prompt)
        db.session.commit()
        response_data = {
            "message": "AI prompt created successfully.",
            "ai_prompt": new_prompt.to_dict()
        }
        return jsonify(response_data), 201
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback the session in case of a database error
        logger.error(f"Database error on AI prompt creation: {str(e)}")
        return jsonify({"error": "Database error occurred"}), 500
    except Exception as e:
        logger.error(f"An unexpected error occurred on AI prompt creation: {str(e)}")
        return jsonify({"error": "An internal server error occurred"}), 500

@ai_prompt_routes.route('/ai-prompts/<uuid:prompt_id>', methods=['GET'])
@api_key_required
@token_required
def get_ai_prompt(current_user, prompt_id):
    try:
        ai_prompt = AiPrompt.query.get(prompt_id)
        if ai_prompt:
            return jsonify({"form_request": ai_prompt.to_dict()}), 200
        else:
            return jsonify({"error": "No Ai prompt record found"}), 404
    except Exception as e:
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

@ai_prompt_routes.route('/ai-prompts/<uuid:prompt_id>', methods=['PUT'])
@api_key_required
@token_required
def update_ai_prompt(current_user, prompt_id):
    try:
        data = request.get_json()
        ai_prompt = AiPrompt.query.get(prompt_id)
        if not ai_prompt:
            return jsonify({"error": "AiPrompt not found"}), 404

        if 'prompt' in data:
            ai_prompt.prompt = data['prompt']
        if 'name' in data:
            ai_prompt.name = data['name']
        if 'model' in data:
            ai_prompt.model = data['model']
        if 'pb_form_id' in data:
            ai_prompt.pb_form_id = data['pb_form_id']
        ai_prompt.updated_at = datetime.utcnow()
        db.session.commit()
        return jsonify({"message": "AiPrompt updated successfully", "ai_prompt": ai_prompt.to_dict()}), 200
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error updating AI prompt: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error updating AI prompt: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

@ai_prompt_routes.route('/ai-prompts', methods=['GET'])
@api_key_required
@token_required
def get_ai_prompts(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        query = AiPrompt.query
        ai_prompts = query.order_by(AiPrompt.created_at.desc()).paginate(page=page, per_page=per_page)
        ai_prompts_json = [record.to_dict() for record in ai_prompts.items]
        pagination_data = {
            "total_count": ai_prompts.total,
            "page": page,
            "per_page": per_page,
            "total_pages": ai_prompts.pages,
            "prev_page": url_for('ai_prompt_routes.get_ai_prompts', page=ai_prompts.prev_num, per_page=per_page) if ai_prompts.has_prev else None,
            "next_page": url_for('ai_prompt_routes.get_ai_prompts', page=ai_prompts.next_num, per_page=per_page) if ai_prompts.has_next else None,
        }
        response_data = {
            "ai_prompts": ai_prompts_json,
            "pagination": pagination_data
        }
        return jsonify(response_data), 200
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error retrieving AI prompts: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving AI prompts: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500
