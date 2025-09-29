from sqlalchemy import Column, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from ..database import db

class Task(db.Model):
    __tablename__ = "tasks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="created")

    # Who created / assigned
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("user.id"), nullable=False)
    assigned_to_id = Column(UUID(as_uuid=True), ForeignKey("user.id"), nullable=False)

    created_by = relationship("User", foreign_keys=[created_by_id], back_populates="tasks_created")
    assigned_to = relationship("User", foreign_keys=[assigned_to_id], back_populates="tasks_assigned")

    # Polymorphic relationship
    related_table = Column(String(50), nullable=True)  # "client_record", "order", "session"
    related_id = Column(String(50), nullable=True)     # primary key of the related record

    # Logs of status/assignment changes
    logs = Column(JSONB, nullable=False, default=list)

    comments = relationship("TaskComment", back_populates="task", cascade="all, delete-orphan")

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    due_date = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    # -----------------------
    # Helper Methods
    # -----------------------
    def add_log(self, status=None, assigned_to_id=None, user_id=None):
        """Append a log entry to the logs JSONB"""
        entry = {
            "status": status or self.status,
            "assigned_to": str(assigned_to_id) if assigned_to_id else str(self.assigned_to_id),
            "by": str(user_id) if user_id else str(self.created_by_id),
            "timestamp": datetime.utcnow().isoformat()
        }
        self.logs.append(entry)
        self.updated_at = datetime.utcnow()

    def to_dict(self):
        from .client_record import ClientRecord
        from .pb_session import PbSession
        from .order import Order
        MODEL_REGISTRY = {
            "ClientRecord": ClientRecord,
            "PbSession": PbSession,
            "Order": Order,
        }

        related_record_data = None
        if self.related_table and self.related_id:
            table_class = MODEL_REGISTRY.get(self.related_table)
            if table_class:
                related_record = db.session.get(table_class, self.related_id)
                if table_class == ClientRecord:
                    related_record_data = f"{related_record.first_name} {related_record.last_name} ({related_record.email}) ({related_record.mobile_phone})"
        return {
            "id": str(self.id),
            "title": self.title,
            "body": self.body,
            "status": self.status.capitalize() if self.status else None,
            "created_by_id": str(self.created_by_id) if self.created_by_id else None,
            "assigned_to_id": str(self.assigned_to_id) if self.assigned_to_id else None,
            "related_table": self.related_table,
            "related_id": self.related_id,
            "related_record": related_record_data,  # dynamically included
            "assigned_to": f"{self.assigned_to.first_name} {self.assigned_to.last_name}" if self.assigned_to else None,
            "created_by": f"{self.created_by.first_name} {self.created_by.last_name}" if self.created_by else None,
            "logs": self.logs,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "is_active": self.is_active,
            "comments": [comment.to_dict() for comment in self.comments]
        }
    def __repr__(self):
        return f"<Task(id={self.id}, title='{self.title}', status='{self.status}', assigned_to='{self.assigned_to_id}')>"