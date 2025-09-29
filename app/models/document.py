from sqlalchemy.exc import SQLAlchemyError
from ..database import db
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Float, Enum
import uuid

from app.models import ClientRecord


class Document(db.Model):
    __tablename__ = 'documents'


    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    file_name = Column(String(length=255), nullable=False)
    url = Column(String(length=512), nullable=False)
    resource = Column(String(length=255), nullable=True)
    resource_id = Column(String(length=255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
    	return f"<Document {self.file_name} linked to {self.resource} ID {self.resource_id}>"

    def to_dict(self):
        client_record_data = {}
        if self.resource == "ClientRecord":
            client_record = ClientRecord.query.get(self.resource_id)
            client_record_data['name'] = f"{client_record.first_name} {client_record.last_name}"
            client_record_data['email'] = client_record.email

        return {
            "id": str(self.id),
            "file_name": self.file_name,
            "url": self.url,
            "resource": self.resource,
            "resource_id": self.resource_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        } | client_record_data