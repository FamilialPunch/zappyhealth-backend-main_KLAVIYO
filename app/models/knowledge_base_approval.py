from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean, ForeignKey
from ..database import db
from datetime import datetime
from sqlalchemy.orm import relationship
import uuid
from sqlalchemy.dialects.postgresql import UUID

class KnowledgeBaseApproval(db.Model):

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    approved = Column(Boolean, nullable=False, default=False)
    category_id = Column(UUID(as_uuid=True), ForeignKey('category.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    category = relationship("Category", back_populates="knowledge_base_approvals")

    def __init__(self, question, answer, approved, category_id):
        self.question = question
        self.answer = answer
        self.category_id = category_id

    def to_dict(self):
        return {
            'id': self.id,
            'question': self.question,
            'answer': self.answer,
            'approved': self.approved,
            'category': self.category.name,
            'category_id': self.category.id,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }