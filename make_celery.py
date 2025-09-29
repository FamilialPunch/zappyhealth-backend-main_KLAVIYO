import os
from app import create_app
import rollbar
from dotenv import load_dotenv
from celery.signals import task_failure

load_dotenv()
ROLLBAR_TOKEN = os.getenv("ROLL_BAR_TOKEN")
ROLLBAR_ENV = os.getenv("ROLLBAR_ENV")

flask_app = create_app()
celery_app = flask_app.extensions["celery"]

rollbar.init(
    access_token=ROLLBAR_TOKEN,
    environment=ROLLBAR_ENV,
    root=os.path.dirname(os.path.realpath(__file__)),
    enabled=bool(os.getenv('ROLLBAR_ENABLED', 'false').lower() == 'true'),
)

@task_failure.connect
def handle_task_failure(**kwargs):
    rollbar.report_exc_info(extra_data=kwargs)
