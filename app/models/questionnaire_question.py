from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
import uuid
from app import db

class QuestionnaireQuestion(db.Model):

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    questionnaire_id = Column(UUID(as_uuid=True), ForeignKey('questionnaire.id'), nullable=False)
    question = Column(String(255), nullable=False)
    options = Column(JSONB, nullable=True)
    type = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    questionnaire = relationship('Questionnaire', back_populates='questions')

    def __repr__(self):
        return f'<QuestionnaireQuestion {self.question}>'