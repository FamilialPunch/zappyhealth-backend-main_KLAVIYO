import os
from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid
from sqlalchemy.orm import relationship
from ..database import db
account_sid = os.getenv('TWILIO_ACCOUNT_SID')

class SmsLog(db.Model):
    __tablename__ = 'sms_logs'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    client_record_id = Column(String(24), ForeignKey('client_record.id'), nullable=False)
    sms_sid = Column(String(255), nullable=False)
    to_number = Column(String(50), nullable=False)
    from_number = Column(String(50), nullable=False)
    message = Column(Text, nullable=False)
    order_id = Column(UUID(as_uuid=True), ForeignKey('order.id'), nullable=True)
    status = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    order = relationship('Order', back_populates='sms_logs')
    client_record = relationship('ClientRecord', back_populates='sms_logs')

    def __repr__(self):
        return f"<SmsLog {self.id} {self.sms_sid} {self.status}>"

    def to_dict(self):
        client_record_fields = {}
        if self.client_record:
            client_record = self.client_record
            client_record_fields = {
                'first_name': client_record.first_name,
                'last_name': client_record.last_name,
                'email': client_record.email,
            }
        return {
            'id': str(self.id),
            'sms_sid': self.sms_sid,
            'to': self.to_number,
            'from': self.from_number,
            'message': self.message,
            'order_id': str(self.order_id) if self.order_id else None,
            'client_record_id': getattr(self.client_record, 'id', None),
            'status': self.status,
            'log_url': f"https://console.twilio.com/us1/monitor/logs/sms/{account_sid}/{self.sms_sid}",
            'created_at': self.created_at.strftime("%m/%d/%Y %H:%M:%S"),
            'updated_at': self.updated_at.strftime("%m/%d/%Y %H:%M:%S")
        } | client_record_fields
