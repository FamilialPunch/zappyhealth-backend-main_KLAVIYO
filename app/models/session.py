from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from ..database import db  # Adjust the import path based on your project structure
from datetime import datetime
import uuid

class Session(db.Model):

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_record_id = Column(String(24), ForeignKey('client_record.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    valid_till = Column(DateTime, nullable=True)
    session_name = Column(String(100), nullable=True)

    # Define relationship with ClientRecord
    client_record = relationship("ClientRecord", back_populates="sessions")

    def to_dict(self):
        return {
            'id': str(self.id),
            'client_record_id': self.client_record_id,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'valid_till': self.valid_till.isoformat(),
            'session_name': self.session_name
        }