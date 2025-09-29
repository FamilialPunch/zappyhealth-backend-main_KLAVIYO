import logging
from flask import Blueprint, jsonify, request, url_for
from app.models import ClientRecord, Session, Questionnaire, QuestionnaireQuestion, SessionChatHistory
from app.database import db
from datetime import datetime, timedelta

session_routes = Blueprint('session', __name__)
logger = logging.getLogger(__name__)

@session_routes.route('/create-session', methods=['POST'])
def create_session():
    try:
        client_id = request.args.get('client_id')
        client_record = ClientRecord.query.get(client_id)
        if not client_record:
            return jsonify({"error": "Client Record not found"}), 404

        valid_till = datetime.utcnow() + timedelta(days=2)
        session = Session(
            client_record_id=client_id,
            valid_till=valid_till,
            session_name="weekly-evaluation"
        )
        
        db.session.add(session)
        db.session.commit()
        return jsonify({"session_id": str(session.id), "user_id": client_id }), 201
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating session: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

@session_routes.route('/get-client-session/<client_id>', methods=['GET'])
def get_session(client_id):
    try:
        client_record = ClientRecord.query.get(client_id)
        if not client_record:
            return jsonify({"error": "Client Record not found"}), 404

        return jsonify(client_record.to_dict()), 201
    except Exception as e:
        logger.error(f"Error getting client session: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

@session_routes.route('/get-questionnaire/<name>', methods=['GET'])
def get_questionnaire(name):
    try:
        questionnaire = Questionnaire.query.filter_by(name=name).first()
        if not questionnaire:
            return jsonify({"error": "Questionnaire not found"}), 404

        questionnaire_dict = {
            'questionnaire_name': questionnaire.name,
            'questions': []
        }

        for question in questionnaire.questions:
            question_dict = {
                'question_id': str(question.id),
                'question': question.question,
                'options': question.options,
                'type': question.type,
            }
            questionnaire_dict['questions'].append(question_dict)

        return jsonify(questionnaire_dict), 200
    except Exception as e:
        logger.error(f"Error getting questionnaire: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500


@session_routes.route('/fill-questionnaire/session/<session_id>/question/<question_id>', methods=['POST'])
def fill_questionnaire(session_id, question_id):
    values = request.json.get('values')
    question = SessionChatHistory.query.filter_by(
        session_id=session_id,
        questionnaire_question_id=question_id
    ).first()

    try:
        if question:
            question.value = values
        else:
            question = SessionChatHistory(
                session_id=session_id,
                value=values,
                questionnaire_question_id=question_id,
            )
            db.session.add(question)
        db.session.commit()

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Internal server error"}), 500

    return jsonify(question.to_dict()), 200