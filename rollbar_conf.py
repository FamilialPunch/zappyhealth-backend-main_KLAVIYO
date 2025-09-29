import os
import rollbar
import rollbar.contrib.flask
from dotenv import load_dotenv
from flask import got_request_exception

load_dotenv()
ROLL_BAR_TOKEN = os.getenv("ROLL_BAR_TOKEN")
ROLLBAR_ENV = os.getenv("ROLLBAR_ENV")

def init_rollbar(app):
    rollbar.init(
        ROLL_BAR_TOKEN,
        ROLLBAR_ENV,
        root=os.path.dirname(os.path.realpath(__file__)),
        allow_logging_basic_config=False)
    got_request_exception.connect(rollbar.contrib.flask.report_exception, app)