from celery import shared_task
from config import Config
from app.services import refresh_ups_token, update_customer_tags

@shared_task
def refresh_ups_token_job():
    if Config.is_production():
        try:
            refresh_ups_token()
            print("GHL token refreshed successfully.")
        except Exception as e:
            print(f"Error refeshing ghl token: {e}")
            raise

@shared_task
def update_ghl_tag_job(contact_id, status_tag, order_id):
    if Config.is_production():
        try:
            update_customer_tags(contact_id, status_tag, order_id)
            print("GHL tag updated successfully.")
        except Exception as e:
            print(f"Error update ghl tag: {e}")
            raise
