import os
import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
from sqlalchemy.orm import relationship
from sqlalchemy.exc import SQLAlchemyError
from ..database import db
location_id = os.getenv("GO_HIGH_LEVEL_LOCATION_ID")

class EmailLog(db.Model):
    __tablename__ = 'email_logs'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey('order.id'), nullable=True)
    client_record_id = Column(String(24), ForeignKey('client_record.id'), nullable=False)
    message_id = Column(String(255), nullable=True)
    template_id = Column(String(255), nullable=True)
    body = Column(Text, nullable=False)
    name = Column(String(150), nullable=True)
    status = Column(String(50), nullable=False)
    meta_data = Column(JSONB, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    client_record = relationship("ClientRecord", back_populates="email_logs")
    order = relationship("Order", back_populates="email_logs")

    def __repr__(self):
        return f"<EmailLog(id='{self.id}', order_id='{self.order_id}', status='{self.status}')>"

    def to_dict(self):
        client_record_fields = {}
        if self.client_record:
            client_record = self.client_record
            client_record_fields = {
                'first_name': client_record.first_name,
                'last_name': client_record.last_name,
                'email': client_record.email,
                'client_record_id': client_record.id,
                'ghl': f"https://app.gohighlevel.com/v2/location/{location_id}/contacts/detail/{client_record.go_high_level_id}"
            }
        return {
            'id': str(self.id),
            'order_id': str(self.order_id) if self.order_id else None,
            'message_id': self.message_id,
            'template_id': self.template_id,
            'name': self.name,
            'body': self.body,
            'status': self.status,
            'meta_data': self.meta_data,
            'created_at': self.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            'updated_at': self.updated_at.strftime("%Y-%m-%d %H:%M:%S")
        } | client_record_fields