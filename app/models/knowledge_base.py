from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, ForeignKey
from ..database import db
from datetime import datetime
from sqlalchemy.orm import relationship
from sqlalchemy import event
from sqlalchemy.orm.session import Session
import uuid
from sqlalchemy.dialects.postgresql import UUID

class KnowledgeBase(db.Model):

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    sub_category = Column(Text, nullable=False)
    category_id = Column(UUID(as_uuid=True), ForeignKey('category.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    category = relationship("Category", back_populates="knowledge_bases")

    def __init__(self, question, answer, category_id, sub_category):
        self.question = question
        self.answer = answer
        self.category_id = category_id
        self.sub_category = sub_category

    def to_dict(self):
        return {
            'id': self.id,
            'question': self.question,
            'answer': self.answer,
            'category': self.category.name,
            'category_id': self.category.id,
            'sub_category': self.sub_category,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }

def after_create_listener(mapper, connection, target):
    from app.workers import create_and_update_embedding
    create_and_update_embedding.apply_async(args=[target.id])
    print(f"KnowledgeBase record created: {target.id} - {target.question}")

def after_update_listener(mapper, connection, target):
    from app.workers import create_and_update_embedding
    create_and_update_embedding.apply_async(args=[target.id])
    print(f"KnowledgeBase record updated: {target.id} - {target.question}")

def after_delete_listener(mapper, connection, target):
    from app.workers import delete_embedding_record
    delete_embedding_record.apply_async(args=[str(target.id)])
    print(f"KnowledgeBase record deleted: {target.id} - {target.question}")


def after_flush_listener(session, flush_context):
    for instance in session.new:
        if isinstance(instance, KnowledgeBase):
            after_create_listener(None, None, instance)
    for instance in session.dirty:
        if isinstance(instance, KnowledgeBase):
            after_update_listener(None, None, instance)

event.listen(Session, 'after_flush', after_flush_listener)
event.listen(KnowledgeBase, 'after_delete', after_delete_listener)