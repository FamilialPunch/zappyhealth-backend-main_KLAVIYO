from sqlalchemy import Column, String, DateTime, ARRAY
from ..database import db
from datetime import datetime
from sqlalchemy.orm import relationship
import uuid
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.exc import SQLAlchemyError

class Category(db.Model):

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    name = Column(String(50), nullable=False)
    keywords = Column(ARRAY(db.String(50)))
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    intents = relationship("Intent", back_populates="category")
    knowledge_bases = relationship("KnowledgeBase", back_populates="category")
    knowledge_base_approvals = relationship("KnowledgeBaseApproval", back_populates="category")

    def __init__(self, name, keywords):
        self.name = name
        self.keywords = keywords

    def __repr__(self):
        return f"<Category {self.id} {self.name}>"

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'keywords': self.keywords
        }

def find_or_create_category(name):
    try:
        category = Category.query.filter_by(name=name).first()
        if not category:
            category = Category(name=name, keywords=[])
            db.session.add(category)
            db.session.commit()

        return category
    except SQLAlchemyError as e:
        db.session.rollback()
        print(f"Error: {e}")
        return None
