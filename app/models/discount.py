from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime
from sqlalchemy.dialects.postgresql import UUID
import uuid
from sqlalchemy import Column, String, DateTime, Integer, Boolean, Text
from ..database import db

class Discount(db.Model):
    __tablename__ = 'discounts'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(length=255), nullable=True)
    code = Column(String(length=255), unique=True, nullable=True)
    description = Column(Text(), nullable=True)
    amount = Column(Integer(), nullable=False, default=0)
    percentage = Column(Integer(), nullable=False, default=0)
    status = Column(Boolean(), default=True)
    created_at = Column(DateTime(), server_default=db.func.now(), nullable=False)
    updated_at = Column(DateTime(), server_default=db.func.now(), onupdate=db.func.now(), nullable=False)

    def __repr__(self):
        return f"<Discount(id={self.id}, name={self.name}, code={self.code}, amount={self.amount}, percentage={self.percentage}, status={self.status})>"

    def to_dict(self):
        return {
            'id': str(self.id),
            'name': self.name,
            'code': self.code,
            'description': self.description,
            'amount': self.amount,
            'percentage': self.percentage,
            'status': self.status,
            'created_at': self.created_at.isoformat(),  # Convert datetime to ISO format
            'updated_at': self.updated_at.isoformat(),
        }

    @classmethod
    def get_active_discounts(cls):
        """ Helper method to get only active discounts """
        return cls.query.filter_by(status=True).all()

