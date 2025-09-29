from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from ..database import db
from datetime import datetime
from sqlalchemy.orm import relationship
from sqlalchemy.exc import SQLAlchemyError
import uuid
from sqlalchemy.dialects.postgresql import UUID

class Tag(db.Model):
    __tablename__ = 'tag'

    id = Column(String(36), primary_key=True, nullable=False)
    name = Column(String(256), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Tag {self.id} {self.name}>"

    def __init__(self, id, name):
        self.id = id
        self.name = name

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }


def find_or_create_client_tag(data):
    try:
        tag = Tag.query.filter_by(id=data.get('id')).first()
        if tag:
            tag.name = data.get('name')
            tag.updated_at = datetime.utcnow()
        else:
            tag = Tag(id=data.get('id'), name=data.get('name'))
            db.session.add(tag)
        db.session.commit()
        db.session.close()
    except SQLAlchemyError as e:
        db.session.rollback()
        print(f"Error: {e}")
