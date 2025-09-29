import logging
from flask import Blueprint, request, make_response
from app.models import ClientRecord, CrispSession, MessageStore
from app.database import db
from datetime import datetime, timedelta
from config import Config

from app.workers.crisp_chat_worker import send_otp_to_customer, verify_customer_customer_otp, intent_classifier, update_guest_user_data, handle_existing_customer
from app.workers.scheduled.crisp_tasks import assigned_session_back_to_bot
from app.services import check_assignee

crisp_routes = Blueprint('crisp_session', __name__)
logger = logging.getLogger(__name__)

@crisp_routes.route('/chat-app', methods=['POST'])
def crisp_webhook():
    try:
        print(request.get_json())
        body = request.get_json()
        event = body['event']
        query = body.get('data', {}).get('content', '')
        session_id = body.get('data', {}).get('session_id', '')
        website_id = body.get('data', {}).get('website_id', '')
        chat_type = body.get('data', {}).get('type', '')
        user_type = body.get('data', {}).get('name', '')
        guest_email = body.get('data', {}).get('data', {}).get('guest_email', '')
        guest_question = body.get('data', {}).get('data', {}).get('guest_question', '')
        
        if event == "message:send":
            session = find_or_create_session(session_id)
            if session.assigned_to_bot:
                intent_classifier.apply_async(args=[query, session_id, website_id, chat_type])
            else:
                create_message_for_agents(session_id, query, "human")
                logger.info("Session is already assinged to support, bot will not reply.")

        elif event == 'plugin:event':
            session_id = body.get('data', {}).get('data', {}).get('session_id', '')
            session = find_or_create_session(session_id)
            if user_type == "guest_flow":
                update_guest_user_data.apply_async(args=[website_id, session_id, guest_email])
            elif user_type == "handover_to_bot":
                session = CrispSession.query.filter_by(crisp_session_id=session_id).first()
                if check_assignee(session_id):
                    session.set_assigned_to_bot_true()
                    if guest_question:
                        intent_classifier.apply_async(args=[guest_question, session_id, website_id, chat_type])

            elif user_type == "existing_customer_hook":
                data = body.get('data', {}).get('data', {})
                email = body.get('data', {}).get('data', {}).get('email', '')
                handle_existing_customer.apply_async(args=[website_id, session_id, email, user_type, data])

        elif event == "message:received":
            user_nickname = body.get('data', {}).get('user', {}).get('nickname')
            crisp_session = CrispSession.query.filter_by(crisp_session_id=session_id).first()
            if crisp_session and user_nickname and (user_nickname.lower() != "zappy"):
                create_message_for_agents(session_id, query, 'live agent')
            logger.info("Received 'message:received' event.")

        elif event == "message:updated":
            id = body['data']['content']['id']
            if id == "enter-email":
                session_id = body['data']['session_id']
                website_id = body['data']['website_id']
                email = body['data']['content']['value']
                send_otp_to_customer.apply_async(args=[email, session_id, website_id])

            elif id == "enter-otp":
                session_id = body['data']['session_id']
                website_id = body['data']['website_id']
                otp = body['data']['content']['value']
                verify_customer_customer_otp.apply_async(args=[website_id, session_id, otp])

        elif event == "session:set_routing":
            operator_id = body.get('data', {}).get('routing_id')
            crisp_session = CrispSession.query.filter_by(crisp_session_id=session_id).first()
            if operator_id:
                crisp_session.set_assigned_to_bot_false()
                logger.info(f"Session is assinged to Operator --> {operator_id}")
                eta = datetime.utcnow() + timedelta(hours=4)
                # eta = datetime.utcnow() + timedelta(minutes=1)
                assigned_session_back_to_bot.apply_async(args=[session_id], eta=eta)
                logger.info(f"Scheduled task to assigned back to bot at --> {eta}")
            else:
                crisp_session.set_assigned_to_bot_true()
                logger.info(f"Session is assinged back to BOT")

        else:
            logger.info("Unknown event type received.")

        return make_response("OK", 200)

    except Exception as ex:
        logger.error(f"Error processing webhook: {str(ex)}")
        return make_response("OK", 200)

def create_message_for_agents(session_id, query, agent):
    # message = MessageStore(session_id=session_id, message={"data": {"type": agent, "content": query}, "type": agent})
    # db.session.add(message)
    # db.session.commit()
    pass

def find_or_create_session(session_id):
    session = CrispSession.query.filter_by(crisp_session_id=session_id).first()
    if not session:
        try:
            valid_till = datetime.utcnow() + timedelta(days=2)
            assigned_to_bot = not Config.is_production()
            session = CrispSession(
                crisp_session_id=session_id,
                valid_till=valid_till,
                assigned_to_bot=assigned_to_bot
            )
            db.session.add(session)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error creating session: {str(e)}")

    return session



