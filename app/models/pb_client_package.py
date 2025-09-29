from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
import uuid
from sqlalchemy.orm import relationship
from ..database import db
from sqlalchemy.exc import SQLAlchemyError
from .user import User
from .client_record import ClientRecord
from .pb_package import PbPackage

class PbClientPackage(db.Model):
    __tablename__ = 'pb_client_packages'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    client_record_id = Column(String(24), ForeignKey('client_record.id'), nullable=True)  # ForeignKey to client_record
    pb_client_package_id = Column(String(length=24), unique=True, nullable=False)
    pb_package_id = Column(UUID(as_uuid=True), ForeignKey('pb_packages.id'), nullable=True)  # ForeignKey to pb_packages
    user_id = Column(UUID(as_uuid=True), ForeignKey('user.id'), nullable=True)  # ForeignKey to user
    name = Column(String(length=255), nullable=True)
    payment_status = Column(String(length=255), nullable=True)
    confirmation_status = Column(String(length=255), nullable=True)
    hasSessionHistory = Column(Boolean(), default=False)
    is_subscription = Column(Boolean(), default=False)
    cancellable = Column(Boolean(), default=False)
    confirmed = Column(Boolean(), default=False)
    is_ongoing = Column(Boolean(), default=False)
    pb_client_meta_data = Column(JSONB, nullable=False)
    date_created = Column(DateTime(), nullable=False)
    date_modified = Column(DateTime(), nullable=True)
    created_at = Column(DateTime(), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="pb_client_packages")
    pb_package = relationship("PbPackage", back_populates="pb_client_packages")
    client_record = relationship("ClientRecord", back_populates="pb_client_packages")

    def __repr__(self):
        return f"<PbClientPackage {self.pb_client_package_id} {self.name}>"

    def __init__(self, pb_client_package_id, name=None, payment_status=None, confirmation_status=None, 
                 hasSessionHistory=False, is_subscription=False, cancellable=False, confirmed=False, 
                 is_ongoing=False, pb_client_meta_data=None, user_id=None, client_record_id=None, 
                 pb_package_id=None, date_modified=None, date_created=None):
        self.pb_client_package_id = pb_client_package_id
        self.name = name
        self.payment_status = payment_status
        self.confirmation_status = confirmation_status
        self.hasSessionHistory = hasSessionHistory
        self.is_subscription = is_subscription
        self.cancellable = cancellable
        self.confirmed = confirmed
        self.is_ongoing = is_ongoing
        self.pb_client_meta_data = pb_client_meta_data or {}
        self.user_id = user_id
        self.client_record_id = client_record_id
        self.pb_package_id = pb_package_id
        self.date_created = date_created
        self.date_modified = date_modified

    def to_dict(self):
        return {
            'id': str(self.id),
            'pb_client_package_id': self.pb_client_package_id,
            'name': self.name,
            'payment_status': self.payment_status,
            'confirmation_status': self.confirmation_status,
            'hasSessionHistory': self.hasSessionHistory,
            'is_subscription': self.is_subscription,
            'cancellable': self.cancellable,
            'confirmed': self.confirmed,
            'is_ongoing': self.is_ongoing,
            # 'pb_client_meta_data': self.pb_client_meta_data,
            'client_record_id': self.client_record_id,
            'pb_package_id': str(self.pb_package_id) if self.pb_package_id else None,
            'user_id': str(self.user_id) if self.user_id else None,
            'date_created': self.date_created.strftime("%m/%d/%Y"),
            'date_modified': self.date_modified.strftime("%m/%d/%Y"),
            # 'end_date': get_end_date(self),
            # 'next_plan': get_next_plan(self),
        }

    @staticmethod
    def find_or_create(data):
        from app.helpers.time_zone_helper import date_formatter_for_pb
        try:
            pb_client_package = PbClientPackage.query.filter_by(pb_client_package_id=data['id']).first()
            print(data.get(id))
            print(data.get(id))
            print(data.get("clientRecord", {}))
            user_id = None
            if 'consultant' in data and 'id' in data['consultant']:
                print(data.get("consultant").get("id"))
                print(data.get("consultant").get("id"))
                print(data.get("consultant").get("id"))
                user_id = User.query.filter_by(pb_consultant_id=data['consultant']['id']).first().id

            pb_package = PbPackage.query.filter_by(package_id=data.get('package').get('id')).first()

            if pb_client_package:
                pb_client_package.payment_status = data.get('paymentStatus', pb_client_package.payment_status)
                pb_client_package.confirmation_status = data.get('confirmationStatus', pb_client_package.confirmation_status)
                pb_client_package.hasSessionHistory = data.get('hasSessionHistory', pb_client_package.hasSessionHistory)
                pb_client_package.is_subscription = data.get('isSubscription', pb_client_package.is_subscription)
                pb_client_package.cancellable = data.get('cancellable', pb_client_package.cancellable)
                pb_client_package.confirmed = data.get('confirmed', pb_client_package.confirmed)
                pb_client_package.is_ongoing = data.get('isOngoing', pb_client_package.is_ongoing)
                pb_client_package.pb_client_meta_data = data
                pb_client_package.date_modified = date_formatter_for_pb(data.get('dateModified'))
                pb_client_package.user_id = user_id

                db.session.commit()
                print(f"PbClientPackage updated --> {pb_client_package.pb_client_package_id}")
                return pb_client_package
            else:
                client_record = data.get("clientRecord", {})
                client_record_id = client_record.get('id')
                if not client_record_id:
                    print(f"Error: Missing clientRecord or clientRecord id in data.")
                    return None

                client_record = ClientRecord.query.get(client_record_id)
                if not client_record:
                    from app.services import get_client
                    client_record = get_client(client_record_id)

                if not data.get('dateModified'):
                    data['dateModified'] = data.get('dateCreated')

                new_pb_client_package = PbClientPackage(
                    pb_client_package_id=data['id'],
                    name=data.get('name'),
                    payment_status=data.get('paymentStatus'),
                    confirmation_status=data.get('confirmationStatus'),
                    hasSessionHistory=data.get('hasSessionHistory', False),
                    is_subscription=data.get('isSubscription', False),
                    cancellable=data.get('cancellable', False),
                    confirmed=data.get('confirmed', False),
                    is_ongoing=data.get('isOngoing', False),
                    pb_client_meta_data=data,
                    user_id=user_id,
                    client_record_id=client_record.id,
                    pb_package_id=pb_package.id if pb_package else None,
                    date_modified=date_formatter_for_pb(data.get('dateModified')),
                    date_created=date_formatter_for_pb(data.get('dateCreated'))
                )
                db.session.add(new_pb_client_package)
                db.session.commit()
                print(f"PbClientPackage created --> {new_pb_client_package.pb_client_package_id}")
                return new_pb_client_package
        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Error: {e}")
            return None

PLAN_MAP = {
    "Semaglutide Weight Loss Program - Month to Month": 1,
    "Semaglutide Weight Loss Program - 3 Month Package": 3,
    "Semaglutide Weight Loss Program - 9 Month Package": 9,
    "Tirzepatide Weight Loss Program - Month to Month": 1,
    "Tirzepatide Weight Loss Program - 3 Month Package": 3,
    "Tirzepatide Weight Loss Program - 9 Month Package": 9,
}

def get_next_plan(pb_package):
    plan, price = get_next_payment_plan(pb_package)
    return {
        'next_payment_plan': plan,
        'start_date': get_end_date(pb_package),
        'price': price,
        'next_payment_date': '2024-12-01',
        'next_invoice_amount': '249',
    }

def get_next_payment_plan(pb_package):
    if "Month to Month" in pb_package.name:
        return 'N/A', 'N/A'
    elif "Semaglutide" in pb_package.name:
        return "Semaglutide Weight Loss Program - Month to Month", 249
    elif "Tirzepatide" in pb_package.name:
        return "Tirzepatide Weight Loss Program - Month to Month", 349
    else:
        return "N/A", "N/A"

def get_end_date(pb_package):
    month = PLAN_MAP.get(pb_package.name, None)
    return pb_package.date_created + relativedelta(months=month) if month else "N/A"

