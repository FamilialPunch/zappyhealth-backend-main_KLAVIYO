from sqlalchemy.exc import SQLAlchemyError
from ..database import db
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
from sqlalchemy.orm.session import Session
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Float, Enum
import uuid

# log_type_enum = Enum('api', 'webhook', name='log_type_enum')

class ApiLog(db.Model):
    __tablename__ = 'api_logs'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    path = Column(String, nullable=False)
    method = Column(String, nullable=False)
    request_data = Column(JSONB, nullable=True)
    status = Column(Integer, nullable=False)
    log_type = Column(String(60), nullable=True)
    response_data = Column(JSONB, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<APILog(id={self.id}, path={self.path}, method={self.method}, status={self.status})>"

    def to_dict(self):
        return {
            'id': str(self.id),  # Convert UUID to string for JSON serialization
            'path': self.path,
            'method': self.method,
            'request_data': self.request_data,
            'status': self.status,
            'log_type':self.log_type,
            'response_data': self.response_data,
            'created_at': self.created_at.isoformat(),  # Convert datetime to ISO format
        }