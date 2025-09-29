from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from ..database import db
from datetime import datetime
from sqlalchemy.orm import relationship
import uuid
from sqlalchemy.dialects.postgresql import UUID

class Intent(db.Model):

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    question = Column(Text, nullable=False)
    category_id = Column(UUID(as_uuid=True), ForeignKey('category.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    category = relationship("Category", back_populates="intents")

    def __init__(self, question, category_id):
        self.question = question
        self.category_id = category_id

    def to_dict(self):
        return {
            'id': self.id,
            'question': self.question,
            'category': self.category.name,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }