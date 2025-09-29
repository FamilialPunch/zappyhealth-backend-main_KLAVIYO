from sqlalchemy import Column, String, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from ..database import db  # Adjust the import path based on your project structure
from datetime import datetime
import uuid

class SessionChatHistory(db.Model):

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), db.ForeignKey('session.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    value = Column(JSONB, nullable=True)
    questionnaire_question_id = db.Column(db.UUID(as_uuid=True), db.ForeignKey('questionnaire_question.id'), unique=True)

    # Define relationship with Session
    session = relationship("Session", backref="session_chat_history")
    questionnaire = relationship('QuestionnaireQuestion', uselist=False, backref='session_chat_history')

    def to_dict(self):
        return {
            'id': str(self.id),
            'session_id': str(self.session_id),
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'questionnaire_question_id': self.questionnaire_question_id,
            'value': self.value,
        }
