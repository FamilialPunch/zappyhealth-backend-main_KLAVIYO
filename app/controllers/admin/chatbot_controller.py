import logging
from flask import Blueprint, jsonify, request, url_for
from datetime import datetime, timedelta
from sqlalchemy.exc import SQLAlchemyError

from app.models import ClientRecord, TestSession
from app.database import db
from app.helpers.login_helper import api_key_required, token_required
from app.workers import *
from app.helpers.replier import session_messages

chat_session = Blueprint('chat_session', __name__)
logger = logging.getLogger(__name__)

@chat_session.route('/test-sessions/<client_id>', methods=['POST'])
@api_key_required
@token_required
def create_session(current_user, client_id):
    try:
        client = ClientRecord.query.get(client_id)

        if not client:
            return jsonify({"error": "Client Record not found"}), 404

        session = TestSession(
            client_record_id = client_id,
            user_id = current_user.id
        )
        db.session.add(session)
        db.session.commit()
        return jsonify({"session_id": session.id, "user_id": current_user.id}), 201
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating session: {str(e)}")



@chat_session.route('/chats/<uuid:session_id>', methods=['POST'])
@api_key_required
@token_required
def bot_response(current_user, session_id):
    try:
        data = request.get_json()
        query = data.get("query")
        session = TestSession.query.get(session_id)

        if not session:
            return jsonify({"error": "Session not found"}), 404

        response = intent_classifier(query, str(session.id), "", "text", True)

        return jsonify({"bot-reply": response})
    except Exception as e:
        return jsonify({"error": f"Unexpected error occurred:--> {e}"}), 401

@chat_session.route('/sessions', methods=['GET'])
@api_key_required
@token_required
def get_sessions(current_user):
    try:
        client_id = request.args.get("client_id")
        page = request.args.get("page", 1, type=int)
        per_page = request.args.get("per_page", 10, type=int)

        sessions_query = TestSession.query.filter_by(user_id=str(current_user.id))
        if client_id:
            sessions_query = sessions_query.filter_by(client_record_id=client_id)

        sessions_paginated = sessions_query.paginate(page=page, per_page=per_page)
        sessions_json = [session.to_dict() for session in sessions_paginated.items]
        pagination_data = {
            "total_count": sessions_paginated.total,
            "page": page,
            "per_page": per_page,
            "total_pages": sessions_paginated.pages,
            "prev_page": url_for('chat_session.get_sessions', page=sessions_paginated.prev_num, per_page=per_page, _external=True) if sessions_paginated.has_prev else None,
            "next_page": url_for('chat_session.get_sessions', page=sessions_paginated.next_num, per_page=per_page, _external=True) if sessions_paginated.has_next else None,
        }
        return jsonify({"sessions": sessions_json, "pagination": pagination_data}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": "Database Error", "details": str(e)}), 500
    except Exception as e:
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500

@chat_session.route('/sessions/<uuid:session_id>/messages', methods=['GET'])
@api_key_required
@token_required
def get_session_messages(current_user, session_id):
    try:
        messages_json = session_messages(session_id)
        return jsonify({"messages": messages_json}), 200
    except Exception as e:
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500

@chat_session.route('/voice_sessions/<string:session_id>/messages', methods=['GET'])
@api_key_required
@token_required
def get_voice_session_messages(current_user, session_id):
    try:
        messages_json = session_messages(session_id)
        return jsonify({"messages": messages_json}), 200
    except Exception as e:
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500

