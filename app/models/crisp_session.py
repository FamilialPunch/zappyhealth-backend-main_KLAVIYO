from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from ..database import db
from datetime import datetime
import uuid

class CrispSession(db.Model):

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    crisp_session_id = Column(String, unique=True, index=True)
    client_record_id = Column(String(24), ForeignKey('client_record.id'), nullable=True)
    verified = Column(Boolean, default=False)
    assigned_to_bot = Column(Boolean, default=True)
    conversation_messages = Column(JSONB, nullable=True)
    conversation_processed = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    valid_till = Column(DateTime, nullable=False)

    people_data = Column(JSONB, nullable=True)
    conversation_data = Column(JSONB, nullable=True)
    raw_message_data = Column(JSONB, nullable=True)
    people_id = Column(String(255), index=True, nullable=True)
    email = Column(String(255), index=True, nullable=True)
    phone_number = Column(String(255), index=True, nullable=True)

    client_record = relationship("ClientRecord", back_populates="crisp_sessions")

    def set_assigned_to_bot_false(self):
        self.assigned_to_bot = False
        db.session.commit()

    def set_assigned_to_bot_true(self):
        self.assigned_to_bot = True
        db.session.commit()

    def to_dict(self):
        return {
            "id": str(self.id),
            "crisp_session_id": self.crisp_session_id,
            "client_record_id": self.client_record_id,
            "verified": self.verified,
            "assigned_to_bot": self.assigned_to_bot,
            "conversation_processed": self.conversation_processed,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "valid_till": self.valid_till.isoformat() if self.valid_till else None,
            "people_id": self.people_id,
            "email": self.email,
            "phone_number": self.phone_number,
            "people_data": self.people_data,
            "conversation_data": self.conversation_data,
            "raw_message_data": self.raw_message_data,
            "conversation_messages": self.conversation_messages,
        }

    def __repr__(self):
        return f"<CrispSession(id={self.id}, crisp_session_id={self.crisp_session_id}, email={self.email}, phone={self.phone_number}, verified={self.verified})>"