from sqlalchemy.exc import SQLAlchemyError
from ..database import db
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text, event, func, and_
import uuid
from .client_record import ClientRecord, format_phone_number


class Blacklist(db.Model):
    __tablename__ = 'blacklists'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    value = Column(String(255), unique=True, nullable=True)  # Email/Phone (nullable for address)
    category = Column(String(50), nullable=False)  # 'email', 'phone', 'address'
    address = Column(JSONB, nullable=True)  # JSONB for structured addresses
    description = Column(Text, nullable=True)  # Optional reason for blacklisting
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Blacklist(id={self.id}, category={self.category}, value={self.value})>"

    def to_dict(self):
        return {
            'id': str(self.id),
            'value': self.value,
            'category': self.category,
            'address': self.address,
            'description': self.description,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }

def after_blacklist_insert(mapper, connection, target):
    session = db.session.object_session(target)
    state = db.inspect(target)
    try:
        if target.category == 'Email' and target.value:
            clients = session.query(ClientRecord).filter(
                func.lower(ClientRecord.email) == target.value.lower()
            ).all()
        elif target.category == 'Mobile' and target.value:
            clients = session.query(ClientRecord).filter(
                ClientRecord.mobile_phone == format_phone_number(target.value)
            ).all()
        elif target.category == 'Address' and target.address:
            address = target.address or {}
            country_val = (address.get('country') or "").lower()
            normalized_country = 'us' if country_val in {'us', 'united states'} else country_val
            clients = session.query(ClientRecord).filter(
                and_(
                    func.lower(func.coalesce(ClientRecord.profile['address']['street'].astext, '')) == address.get('street', '').lower(),
                    func.lower(func.coalesce(ClientRecord.profile['address']['locality'].astext, '')) == address.get('city', '').lower(),
                    func.lower(func.coalesce(ClientRecord.profile['address']['region'].astext, '')) == address.get('state', '').lower(),
                    func.lower(func.coalesce(ClientRecord.profile['address']['postalCode'].astext, '')) == address.get('postal_code', '').lower(),
                    func.lower(func.coalesce(ClientRecord.profile['address']['country'].astext, '')) == normalized_country
                )
            ).all()
        else:
            clients = []

        for client in clients:
            if client.profile is None:
                client.profile = {}
            update_data = {'blacklisted': True}
            session.query(ClientRecord).filter_by(id=client.id).update(update_data)

    except SQLAlchemyError as e:
        session.rollback()
        print(f"Error in blacklist event listener for blacklist {target.id}: {str(e)}")
    except Exception as e:
        session.rollback()
        print(f"Unexpected error in blacklist event listener for blacklist {target.id}: {str(e)}")

event.listen(Blacklist, 'after_insert', after_blacklist_insert)