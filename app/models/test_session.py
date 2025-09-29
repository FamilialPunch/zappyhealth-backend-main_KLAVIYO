from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from ..database import db
from datetime import datetime
import uuid

class TestSession(db.Model):

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    verified = Column(Boolean, default=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey('user.id'), nullable=False)
    client_record_id = Column(String(24), ForeignKey('client_record.id'), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    client_record = relationship("ClientRecord", back_populates="test_sessions")
    user = relationship("User", back_populates="test_sessions")

    def mark_verified(self):
        self.verified = True
        db.session.commit()


    def to_dict(self):
        return {
            'id': self.id,
            'verified': self.verified,
            'user_id': self.user_id,
            'client_record_id': self.client_record_id,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }