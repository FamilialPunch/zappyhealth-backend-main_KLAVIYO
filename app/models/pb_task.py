from sqlalchemy import Column, String, DateTime, Boolean, Integer, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
import uuid
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import relationship
from ..database import db
from .client_record import ClientRecord
from .user import User

class PbTask(db.Model):
    __tablename__ = 'pb_tasks'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    pb_task_id = Column(String(24), nullable=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey('user.id'), nullable=True)
    client_record_id = Column(String(24), ForeignKey('client_record.id'), nullable=False)
    due_date = Column(DateTime, nullable=True)
    duration = Column(Integer, nullable=True)
    completed = Column(Boolean, default=False)
    past_due = Column(Boolean, default=False)
    all_day = Column(Boolean, default=False)
    reminder_type = Column(String(24), nullable=True)
    priority = Column(String(24), nullable=True)
    title = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    message = Column(Text(), nullable=True)
    task_meta_data = Column(JSONB, nullable=False)
    archived = Column(Boolean(), nullable=True, default=False)
    created_at = Column(DateTime, server_default=db.func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=db.func.now(), onupdate=db.func.now(), nullable=False)

    date_created = Column(DateTime(), nullable=False)
    date_modified = Column(DateTime(), nullable=False)

    user = relationship("User", back_populates="pb_tasks")
    client_record = relationship("ClientRecord", back_populates="pb_tasks")

    def __repr__(self):
        return f"<PbTask {self.id} {self.title}>"

    def __init__(self, pb_task_id, user_id, client_record_id, due_date, duration, date_created, date_modified,
                 completed=False, past_due=False, all_day=False, reminder_type=None,
                 priority=None, title=None, notes=None, task_meta_data=None):
        self.pb_task_id = pb_task_id
        self.user_id = user_id
        self.client_record_id = client_record_id
        self.due_date = due_date
        self.duration = duration
        self.completed = completed
        self.past_due = past_due
        self.all_day = all_day
        self.reminder_type = reminder_type
        self.priority = priority
        self.title = title
        self.notes = notes
        self.task_meta_data = task_meta_data

    def to_dict(self):
        consultant = self.user
        client = self.client_record
        return {
            'id': str(self.id),
            'pb_task_id': self.pb_task_id,
            'user_id': str(self.user_id) if self.user_id else None,
            'client_record_id': self.client_record_id,
            'first_name': client.first_name,
            'last_name': client.last_name,
            'email': client.email,
            'verification_status': self.client_record.is_verified(),
            'consultant_id': consultant.pb_consultant_id,
            'consultant': f"{consultant.first_name} {consultant.last_name}",
            'due_date': self.due_date,
            'duration': self.duration,
            'completed': self.completed,
            'past_due': self.past_due,
            'all_day': self.all_day,
            'reminder_type': self.reminder_type,
            'priority': self.priority,
            'title': self.title,
            'notes': self.notes,
            'message': self.message,
            'archived': self.archived,
            # 'task_meta_data': self.task_meta_data,
            'date_created': self.date_created.strftime("%m/%d/%Y") if self.date_created else self.created_at.strftime("%m/%d/%Y"),
            'date_modified': self.date_modified.strftime("%m/%d/%Y") if self.date_modified else self.updated_at.strftime("%m/%d/%Y"),
        }

    @staticmethod
    def find_or_create(data):
        try:
            pb_task = PbTask.query.filter_by(pb_task_id=data['id']).first()
            user_id = User.query.filter_by(pb_consultant_id=data.get('consultant').get('id')).first().id

            if pb_task:
                pb_task.due_date = data.get('dueDate', pb_task.due_date)
                pb_task.duration = data.get('duration', pb_task.duration)
                pb_task.completed = data.get('completed', pb_task.completed)
                pb_task.past_due = data.get('pastDue', pb_task.past_due)
                pb_task.all_day = data.get('allDay', pb_task.all_day)
                pb_task.reminder_type = data.get('reminderType', pb_task.reminder_type)
                pb_task.priority = data.get('priority', pb_task.priority)
                pb_task.title = data.get('title', pb_task.title)
                pb_task.notes = data.get('notes', pb_task.notes)
                pb_task.date_created = data.get('dateCreated', pb_task.date_created)
                pb_task.date_modified = data.get('dateModified', pb_task.date_modified)
                pb_task.user_id = user_id
                pb_task.task_meta_data = data

                db.session.commit()
                print(f"Task updated --> {pb_task.id}")
                return pb_task
            else:
                client_record = data.get("clientRecord", {})
                client_record_id = client_record.get('id')
                if not client_record_id:
                    print(f"Error: Missing clientRecord or clientRecord id in data.")
                    return None

                client_record = ClientRecord.query.get(client_record_id)
                if not client_record:
                    print(client_record_id)
                    from app.services import get_client
                    client_record = get_client(client_record_id)

                new_pb_task = PbTask(
                    pb_task_id=data['id'],
                    user_id=user_id,
                    client_record_id=client_record.id,
                    due_date=data.get('dueDate'),
                    duration=data.get('duration'),
                    date_created=data.get('dateCreated'),
                    date_modified=data.get('dateModified'),
                    completed=data.get('completed', False),
                    past_due=data.get('pastDue', False),
                    all_day=data.get('allDay', False),
                    reminder_type=data.get('reminderType'),
                    priority=data.get('priority'),
                    title=data.get('title'),
                    notes=data.get('notes'),
                    task_meta_data=data
                )
                db.session.add(new_pb_task)
                db.session.commit()
                print(f"Task created --> {new_pb_task.id}")
                return new_pb_task
        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Error: {e}")
            return None
