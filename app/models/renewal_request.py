from sqlalchemy import Column, String, DateTime, Boolean, Float, ForeignKey, Text
from ..database import db
from datetime import datetime
from sqlalchemy.orm import relationship
import uuid
from .order import Order
from .client_record import ClientRecord
from sqlalchemy.dialects.postgresql import UUID

class RenewalRequest(db.Model):
    __tablename__ = 'renewal_requests'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    client_record_id = Column(String(24), ForeignKey('client_record.id'), nullable=False)
    pb_invoice_id = Column(UUID(as_uuid=True), ForeignKey('pb_invoices.id'), nullable=True)
    order_id = Column(UUID(as_uuid=True), ForeignKey('order.id'), nullable=True)
    package_id = Column(UUID(as_uuid=True), ForeignKey('packages.id'), nullable=True)
    created_by_user_id = Column(UUID(as_uuid=True), ForeignKey('user.id'), nullable=False)
    status = Column(String(50), nullable=False, default='pending')
    creator = Column(String(50), nullable=False)
    dose = Column(Float, nullable=True)
    client_package_id = Column(String(50), nullable=True)
    payment_plan_id = Column(String(50), nullable=True)
    session_series_id = Column(String(50), nullable=True)
    message_to_patient = Column(Text(), nullable=True)
    session_note_id = Column(String(32), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    created_by_user = relationship('User', back_populates='renewal_request_created_by', foreign_keys=[created_by_user_id])
    client_record = relationship("ClientRecord", back_populates="renewal_requests")
    pb_invoice = relationship("PbInvoice", back_populates="renewal_request")
    order = relationship("Order", back_populates="renewal_request")
    package = relationship("Package", back_populates="renewal_requests")

    def to_dict(self):
        return {
            'id': str(self.id),
            'status': self.status,
            'dose': self.dose,
            'creator': self.creator,
            'message_to_patient': self.message_to_patient,
            'session_note_id': self.session_note_id,
            'package': self.package.to_dict() if self.package else None,
            'client_record': self.client_record.to_dict(),
            'pb_invoice': self.pb_invoice.to_dict() if self.pb_invoice else None,
            'order': self.order.to_dict() if self.order else None,
            'order_note': f'https://my.practicebetter.io/#/p/clients/{self.client_record_id}/notes/{self.order.order_note_id}/edit' if self.order else None,
            'created_by_user': self.created_by_user.user_name if self.created_by_user else 'System Generated',
            'payment_plan': f'https://my.practicebetter.io/#/p/paymentplans/{self.payment_plan_id}/view' if self.payment_plan_id else None,
            'client_package': f'https://my.practicebetter.io/#/p/clients/{self.client_record_id}/packages/{self.client_package_id}' if self.client_package_id else None,
            'session_series': f'https://my.practicebetter.io/#/p/schedule/series/{self.session_series_id}/view' if self.session_series_id else None,
            'session_series_id': self.session_series_id,
            'created_at': self.created_at.strftime("%m/%d/%Y"),
            'updated_at': self.updated_at.strftime("%m/%d/%Y"),
        }
