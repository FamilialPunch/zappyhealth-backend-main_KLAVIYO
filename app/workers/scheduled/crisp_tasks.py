from celery import shared_task
from app.models import CrispSession
from app.services import assigned_session_to_bot

@shared_task
def assigned_session_back_to_bot(session_id):
    crisp_session = CrispSession.query.filter_by(crisp_session_id=session_id).first()
    if crisp_session:
        crisp_session.set_assigned_to_bot_true()
        assigned_session_to_bot(session_id)
        print("Assigned to Bot....")

