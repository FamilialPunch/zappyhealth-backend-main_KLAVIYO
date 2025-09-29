from flask import request, g
from sqlalchemy.exc import SQLAlchemyError
from app.models import ApiLog
from app.database import db
import json

def create_api_log(request):
    request_data = request.get_data(as_text=True)  # Get as text
    request_json = json.loads(request_data) if request_data else None
    try:
        new_log = ApiLog(
            path=request.path,
            method=request.method,
            request_data=request_json,
            log_type='webhook',
            status=None,
            response_data=None
        )
        db.session.add(new_log)
        db.session.commit()

        g.log_id = new_log.id
    except SQLAlchemyError as e:
        db.session.rollback()
        print(f"Error creating log entry: {str(e)}")


def update_api_log(status, response_data):
    log_id = getattr(g, 'log_id', None)
    if log_id:
        try:
            log_entry = ApiLog.query.get(log_id)
            if log_entry:
                response_json = json.loads(response_data)

                log_entry.status = status
                log_entry.response_data = response_json
                db.session.commit()
        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Error updating log entry: {str(e)}")


def create_external_api_log(webhook_data: dict):
    try:
        webhook_data["log_type"] = "api"
        new_log = ApiLog(**webhook_data)
        db.session.add(new_log)
        db.session.commit()

    except SQLAlchemyError as e:
        db.session.rollback()
        print(f"Error creating log entry: {str(e)}")
