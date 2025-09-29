from sqlalchemy.exc import SQLAlchemyError
from ..database import db
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
from sqlalchemy.orm.session import Session
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Integer, Float
import uuid

from app.models import PR_FORMS

class AiPrompt(db.Model):
    __tablename__ = 'ai_prompts'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    prompt = Column(Text, nullable=False)
    model = Column(String, nullable=True)
    pb_form_id = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<AiPrompt(id={self.id}, name={self.name}, model={self.model})>"

    def to_dict(self):
        return {
            'id': str(self.id),
            'name': self.name,
            'model': self.model,
            'prompt': self.prompt,
            'pb_form_id': self.pb_form_id,
            'pb_form_name': PR_FORMS.get(self.pb_form_id, {}).get('original_name', '')
        }