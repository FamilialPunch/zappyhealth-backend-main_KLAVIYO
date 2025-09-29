from celery import shared_task
from app.services import send_invoice_reminders

@shared_task
def trigger_reminder_job():
	send_invoice_reminders()
