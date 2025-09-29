from sqlalchemy import Column, String, DateTime, Boolean
from ..database import db
from datetime import datetime
from sqlalchemy.orm import relationship
import uuid
from .order import Order
from .client_record import ClientRecord
from .virtual_follow_up import VirtualFollowUp
from .renewal_request import RenewalRequest
from .form_request import FormRequest
from sqlalchemy.dialects.postgresql import UUID

class User(db.Model):

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    user_name = Column(String(50), nullable=False, unique=True)
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    email = Column(String(100), nullable=False, unique=True)
    password = Column(String(255), nullable=False)
    phone_number = Column(String(20), nullable=True)
    activation_status = Column(String(100), nullable=True)
    pb_consultant_id = Column(String(100), unique=True, nullable=True)
    role = Column(String(100), nullable=True)
    is_owner = Column(Boolean(), nullable=True, server_default='false')
    is_practitioner = Column(Boolean(), nullable=True, server_default='false')
    is_assistant = Column(Boolean(), nullable=True, server_default='false')
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    test_sessions = relationship("TestSession", back_populates="user")
    form_requests = relationship("FormRequest", back_populates="user", foreign_keys="FormRequest.user_id")
    pb_packages = relationship("PbPackage", back_populates="user")
    pb_tasks = relationship("PbTask", back_populates="user")
    pb_sessions = relationship("PbSession", back_populates="user")
    virtual_follow_ups = relationship("VirtualFollowUp", back_populates="user", foreign_keys="VirtualFollowUp.user_id")
    pb_client_packages = relationship("PbClientPackage", back_populates="user")
    orders_created = relationship('Order', back_populates='created_by_user', foreign_keys=[Order.created_by_user_id])
    orders_sent_to_pharmacy = relationship('Order', back_populates='sended_to_pharmacy_by_user', foreign_keys=[Order.sended_to_pharmacy_by_user_id])
    order_soft_deleted_by = relationship('Order', back_populates='order_deleted_by_user', foreign_keys=[Order.order_deleted_by_user_id])
    client_marked_verified_by = relationship('ClientRecord', back_populates='marked_verified_by_user', foreign_keys=[ClientRecord.marked_verified_by_user_id])
    client_followup_email_disabled_by = relationship('ClientRecord', back_populates='followup_email_disabled_by_user', foreign_keys=[ClientRecord.followup_email_disabled_by_user_id])
    renewal_request_created_by = relationship('RenewalRequest', back_populates='created_by_user', foreign_keys=[RenewalRequest.created_by_user_id])
    followup_reviewed_by = relationship('VirtualFollowUp', back_populates='reviewed_by_user', foreign_keys=[VirtualFollowUp.reviewed_by_user_id])
    ic_reviewed_by = relationship('FormRequest', back_populates='reviewed_by_user', foreign_keys=[FormRequest.reviewed_by_user_id])

    tasks_created = relationship(
        "Task",
        back_populates="created_by",
        foreign_keys="Task.created_by_id"
    )

    # tasks assigned to the user
    tasks_assigned = relationship(
        "Task",
        back_populates="assigned_to",
        foreign_keys="Task.assigned_to_id"
    )

    comments = relationship(
        "TaskComment",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    def to_dict(self):
        return {
            'id': self.id,
            'user_name': self.user_name,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'email': self.email,
            'phone_number': self.phone_number,
            'activation_status': self.activation_status,
            'pb_consultant_id': self.pb_consultant_id,
            'role': self.role,
            'is_owner': self.is_owner,
            'is_practitioner': self.is_practitioner,
            'is_assistant': self.is_assistant,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }