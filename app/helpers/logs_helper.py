from app.models import SmsLog, Order, EmailLog
from datetime import datetime, time, timedelta
from app.database import db

def create_sms_log(sms_sid, to_number, from_number, message, order_id, client_record_id, status):
    sms_log = SmsLog(
        sms_sid=sms_sid,
        to_number=to_number,
        from_number=from_number,
        message=message,
        order_id=order_id,
        status=status,
        client_record_id=client_record_id,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.session.add(sms_log)
    db.session.commit()

def create_email_log(client_record_id, message_id, status, name, meta_data, order_id=None, template_id=None, body=''):
    email_log = EmailLog(
        order_id=order_id,
        client_record_id=client_record_id,
        message_id=message_id,
        template_id=template_id,
        body=body,
        name=name,
        status=status,
        meta_data=meta_data,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.session.add(email_log)
    db.session.commit()