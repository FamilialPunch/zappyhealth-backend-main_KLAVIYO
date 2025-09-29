from celery import shared_task
from app.services import send_trustpilot_review_ic, send_trustpilot_review_vf, send_session_note_sms_for_ic
from app.models import Order
from config import Config

@shared_task
def send_trustpilot_review_worker_ic(id):
    # send_trustpilot_review_ic(id)
    print("Trustpilot email and sms are turned off")

@shared_task
def send_trustpilot_review_worker_vf(id):
    # send_trustpilot_review_vf(id)
    print("Trustpilot email and sms are turned off")

@shared_task
def send_sesssion_note_ic_sms_worker(id):
    send_session_note_sms_for_ic(id)
    print("IC session note has been send")