from sqlalchemy import Column, String, Float, DateTime, Integer, ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid
from sqlalchemy.orm import relationship
from ..database import db
from .pb_package import PbPackage


DISCOUNTS = {
    "no_discount": "No discount",
    "cup_affiliates": "Affiliates (sema $50 off 1st mo. 3/9 mo subs (199/179). Tirze $50 off 1st mo. 3/9 mo subs (329/299)",
    "cup_FB": "FB patients with no discount",
    "cup-fb2": "FB offer-96off (sema $153/ first month, then $249. subs(199/179), Tirzepatide $253/ first month, then $349/mo. subs (329/299)",
    "cup-fb3": "FB offer (sema $199/ first 3 months, then $249. 3/9 mo subs (199/179), Tirze $299/ first 3 months, then $349). 3/9 mo subs (329/299)",
    "cup_google": "Google (sema $96 off 1st mo, 153. 3/9 mo subs (199/179). Tirze $96 off 1st mo, $253. 3/9 mo subs (329/299)"
}

class Package(db.Model):
    __tablename__ = 'packages'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    pb_package_id = Column(UUID(as_uuid=True), ForeignKey('pb_packages.id'), nullable=True)
    service_type = Column(String(length=255), nullable=True)
    pharmacy_id = Column(UUID(as_uuid=True), ForeignKey('pharmacies.id'), nullable=True)
    medication = Column(String(length=255), nullable=True)
    discount = Column(String(length=255), nullable=True)
    plan = Column(String(length=300), nullable=True)
    invoice_amount = Column(Float(), nullable=True)
    payment_plan_start_after = Column(Integer(), nullable=True)
    payment_plan_duration = Column(Integer(), nullable=True)
    payment_plan_amount = Column(Float(), nullable=True)
    payment_plan_2_duration = Column(Integer(), nullable=True)
    payment_plan_2_amount = Column(Float(), nullable=True)
    created_at = Column(DateTime(), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    invoice_amount_redrock = Column(Float(), nullable=True)
    payment_plan_amount_redrock = Column(Float(), nullable=True)
    invoice_amount_vios = Column(Float(), nullable=True)
    payment_plan_amount_vios = Column(Float(), nullable=True)
    invoice_amount_starter = Column(Float(), nullable=True)
    invoice_amount_starter_redrock = Column(Float(), nullable=True)
    invoice_amount_starter_vios = Column(Float(), nullable=True)
    invoice_amount_boothwyn = Column(Float(), nullable=True)
    invoice_amount_starter_boothwyn = Column(Float(), nullable=True)
    is_active = Column(Boolean(), default=False)
    insurance = Column(Boolean(), nullable=False, default=False)

    pb_package = relationship("PbPackage", back_populates="packages")
    form_request = relationship("FormRequest", back_populates="package", uselist=False)
    virtual_follow_up = relationship("VirtualFollowUp", back_populates="package", uselist=False)
    renewal_requests = relationship("RenewalRequest", back_populates="package")
    pharmacy = relationship("Pharmacy", back_populates="packages")


    def __repr__(self):
        return f"<Package {self.id} {self.medication}>"

    def __init__(self, pb_package_id=None, medication=None, discount=None,
                 invoice_amount=None, payment_plan_start_after=None,
                 payment_plan_duration=None, payment_plan_amount=None,
                 payment_plan_2_duration=None, payment_plan_2_amount=None, plan=None,
                 invoice_amount_boothwyn=None, invoice_amount_starter_boothwyn=None):
        self.pb_package_id = pb_package_id
        self.medication = medication
        self.discount = discount if discount else ''
        self.plan = plan
        self.invoice_amount = invoice_amount
        self.payment_plan_start_after = payment_plan_start_after
        self.payment_plan_duration = payment_plan_duration
        self.payment_plan_amount = payment_plan_amount
        self.payment_plan_2_duration = payment_plan_2_duration
        self.payment_plan_2_amount = payment_plan_2_amount
        self.invoice_amount_boothwyn = invoice_amount_boothwyn
        self.invoice_amount_starter_boothwyn = invoice_amount_starter_boothwyn

    def to_dict(self):
        return {
            'id': str(self.id),
            'pb_package_id': str(self.pb_package.package_id) if self.pb_package else None,
            'pb_package_name': get_pb_package(self),
            'name': self.pb_package.name if self.pb_package else None,
            'plan': self.plan,
            'medication': self.medication,
            'discount_tag': self.discount,
            'discount': DISCOUNTS.get(self.discount),
            'invoice_amount': self.invoice_amount,
            'payment_plan_start_after': self.payment_plan_start_after,
            'payment_plan_duration': self.payment_plan_duration,
            'payment_plan_amount': self.payment_plan_amount,
            'payment_plan_2_duration': self.payment_plan_2_duration,
            'payment_plan_2_amount': self.payment_plan_2_amount,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'invoice_amount_redrock': self.invoice_amount_redrock,
            'payment_plan_amount_redrock': self.payment_plan_amount_redrock,
            'invoice_amount_vios': self.invoice_amount_vios,
            'payment_plan_amount_vios': self.payment_plan_amount_vios,
            'invoice_amount_starter': self.invoice_amount_starter,
            'invoice_amount_starter_redrock': self.invoice_amount_starter_redrock,
            'invoice_amount_starter_vios': self.invoice_amount_starter_vios,
            'invoice_amount_boothwyn': self.invoice_amount_boothwyn,
            'invoice_amount_starter_boothwyn': self.invoice_amount_starter_boothwyn,
            'is_active': self.is_active,
            'insurance': self.insurance,
            'pharmacy': self.pharmacy.name if self.pharmacy else None,
            'service_type': self.service_type,
            'pharmacy_id': str(self.pharmacy_id)

        }

def get_pb_package(self):
    packages = PbPackage.query.all()
    pb_package_name = []
    for package in packages:
        package_name = package.name
        pb_package_name.append({
            'name': package_name,
            'selected': (package.id == self.pb_package_id),
            'pb_package_id': str(package.id)
        })
    return pb_package_name

def save_package(package_data):
    pb_package = PbPackage.query.filter_by(name=package_data.get("Package")).first()
    new_package = Package(
        pb_package_id=pb_package.id,
        medication=package_data.get('Medication'),
        discount=package_data.get('Tag', '').strip(),
        invoice_amount=package_data.get('Invoice Amount'),
        payment_plan_start_after=package_data.get('Start Payment plan after'),
        payment_plan_duration=package_data.get('Payment plan duration'),
        payment_plan_amount=package_data.get('Payment Amount'),
        payment_plan_2_duration=package_data.get('Payment plan 2 duration') or None,
        payment_plan_2_amount=package_data.get('Payment plan 2 amount') or None,
    )
    try:
        db.session.add(new_package)
        db.session.commit()
        return new_package  # Optionally return the saved package
    except Exception as e:
        db.session.rollback()  # Rollback in case of error
        print(f"An error occurred: {e}")
        return None
