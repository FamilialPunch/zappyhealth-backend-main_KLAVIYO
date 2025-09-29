from sqlalchemy.exc import SQLAlchemyError
from ..database import db
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime, timedelta
from sqlalchemy import event
from app.models import ClientRecord
from sqlalchemy.orm.session import Session
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Float
import uuid
from sqlalchemy.exc import SQLAlchemyError

class CheckIn(db.Model):
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    client_record_id = Column(String(24), ForeignKey('client_record.id'), nullable=False)
    date = Column(DateTime, nullable=False)
    weight = Column(Float, nullable=True)
    satisfaction = Column(Integer, nullable=True)
    medication = Column(String(50), nullable=True)
    last_vial_used = Column(String(100))
    adjusted_dose = Column(Float, nullable=True)
    adjusted_units = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    client_record = relationship("ClientRecord", back_populates="check_ins")

    def __init__(self, client_record_id, date, weight=None, satisfaction=None, medication=None, last_vial_used=None, adjusted_dose=None, adjusted_units=None):
        self.client_record_id = client_record_id
        self.date = date
        self.weight = weight
        self.satisfaction = satisfaction
        self.medication = medication
        self.last_vial_used = last_vial_used
        self.adjusted_dose = adjusted_dose
        self.adjusted_units = adjusted_units

    def to_dict(self):
        return {
            'id': str(self.id),
            'practice_better_profile': f"https://my.practicebetter.io/#/p/clients/{self.client_record_id}",
            'first_name': self.client_record.first_name,
            'last_name': self.client_record.last_name,
            'email': self.client_record.email,
            'date': self.date.strftime("%m/%d/%Y"),
            'weight': self.weight,
            'satisfaction': self.satisfaction,
            'medication': self.medication,
            'last_vial_used': self.last_vial_used,
            'adjusted_dose': self.adjusted_dose,
            'adjusted_units': self.adjusted_units
        }