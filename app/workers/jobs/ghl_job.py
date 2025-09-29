from celery import shared_task
from config import Config
from app.services import get_access_token_by_refresh_token, fetch_all_contacts

@shared_task
def refresh_access_token():
    if Config.is_production():
        try:
            get_access_token_by_refresh_token()
            fetch_all_contacts()
            print("Refeshed ghl access token and map contact ids to practice better..")
        except Exception as e:
            print(f"Error refeshing token: {e}")
            raise