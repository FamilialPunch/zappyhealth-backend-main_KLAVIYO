from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
import uuid
from sqlalchemy.orm import relationship
from ..database import db
from sqlalchemy.exc import SQLAlchemyError

class PbPackage(db.Model):
    __tablename__ = 'pb_packages'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    package_id = Column(String(length=24), unique=True, nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey('user.id'), nullable=True)
    name = Column(String(length=255), nullable=True)
    sku = Column(String(length=255), nullable=True)
    is_shared = Column(Boolean(), default=False)
    is_subscription = Column(Boolean(), default=False)
    is_ongoing = Column(Boolean(), default=False)
    client_enrollment_enabled = Column(Boolean(), default=False)
    package_meta_data = Column(JSONB, nullable=False)
    created_at = Column(DateTime(), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="pb_packages")
    packages = relationship("Package", back_populates="pb_package")
    pb_client_packages = relationship("PbClientPackage", back_populates="pb_package")

    def __repr__(self):
        return f"<PbPackage {self.id} {self.package_id}>"

    def __init__(self, package_id, user_id=None, name=None, sku=None, is_shared=False, 
                 is_subscription=False, is_ongoing=False, client_enrollment_enabled=False, 
                 package_meta_data=None):
        self.package_id = package_id
        self.user_id = user_id
        self.name = name
        self.sku = sku
        self.is_shared = is_shared
        self.is_subscription = is_subscription
        self.is_ongoing = is_ongoing
        self.client_enrollment_enabled = client_enrollment_enabled
        self.package_meta_data = package_meta_data or {}

    def to_dict(self):
        return {
            'id': str(self.id),
            'package_id': self.package_id,
            'pb_package_id': str(self.id),
            'user_id': str(self.user_id) if self.user_id else None,
            'name': self.name,
            'sku': self.sku,
            'is_shared': self.is_shared,
            'is_subscription': self.is_subscription,
            'is_ongoing': self.is_ongoing,
            'client_enrollment_enabled': self.client_enrollment_enabled,
            # 'package_meta_data': self.package_meta_data,
            # 'created_at': self.created_at,
            # 'updated_at': self.updated_at
        }

    @staticmethod
    def find_or_create(data):
        from .user import User

        try:
            pb_package = PbPackage.query.filter_by(package_id=data['id']).first()

            user_id = User.query.filter_by(pb_consultant_id=data.get('consultant').get('id')).first().id
            
            if pb_package:
                pb_package.name = data.get('name', pb_package.name)
                pb_package.sku = data.get('sku', pb_package.sku)
                pb_package.is_shared = data.get('isShared', pb_package.is_shared)
                pb_package.is_subscription = data.get('isSubscription', pb_package.is_subscription)
                pb_package.is_ongoing = data.get('isOngoing', pb_package.is_ongoing)
                pb_package.client_enrollment_enabled = data.get('clientEnrollmentEnabled', pb_package.client_enrollment_enabled)
                pb_package.package_meta_data = data
                pb_package.user_id = user_id
                
                db.session.commit()
                print(f"Package updated --> {pb_package.id}")
                return pb_package
            else:
                # Create a new PbPackage
                new_pb_package = PbPackage(
                    package_id=data['id'],
                    name=data.get('name'),
                    sku=data.get('sku'),
                    is_shared=data.get('isShared', False),
                    is_subscription=data.get('isSubscription', False),
                    is_ongoing=data.get('isOngoing', False),
                    client_enrollment_enabled=data.get('clientEnrollmentEnabled', False),
                    package_meta_data=data,
                    user_id=user_id
                )
                db.session.add(new_pb_package)
                db.session.commit()
                print(f"Package created --> {new_pb_package.id}")
                return new_pb_package
        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Error: {e}")
            return None
