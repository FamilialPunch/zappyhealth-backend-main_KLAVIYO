"""
Klaviyo Data Service

This service handles data extraction from the ZappyHealth database models
for synchronization with Klaviyo. It provides structured access to patient
data including profiles, enrollment, forms, payments, and invoice engagement.
"""

from typing import Dict, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc
from app.database import db
from app.models.client_record import ClientRecord
from app.models.order import Order
from app.models.form_request import FormRequest
from app.models.pb_invoice import PbInvoice
from app.models.pb_client_package import PbClientPackage
from app.models.package import Package
from app.models.pb_package import PbPackage


class KlaviyoDataService:
    """Service for extracting patient data for Klaviyo synchronization."""
    
    def __init__(self):
        """Initialize the Klaviyo data service."""
        pass
    
    def get_patient_profile(self, client_id: str) -> Optional[Dict]:
        """
        Extract patient profile data for Klaviyo.
        
        Args:
            client_id: The client record ID
            
        Returns:
            Dict containing patient profile data or None if not found
        """
        try:
            client = db.session.query(ClientRecord).filter_by(id=client_id).first()
            if not client:
                return None
            
            profile_data = {
                'patient_id': client.id,
                'first_name': client.first_name,
                'last_name': client.last_name,
                'email': client.email,
                'phone': client.mobile_phone,
                'date_created': client.date_created.isoformat() if client.date_created else None,
                'time_zone': client.time_zone,
                'user_email': client.user_email,
                'is_active': client.is_active,
                'is_child_record': client.is_child_record,
                'cancel_tag': client.cancel_tag
            }
            
            # Add profile JSON data if available
            if client.profile:
                profile_data['address'] = self._extract_address_from_profile(client.profile)
                profile_data['additional_info'] = client.profile
            
            return profile_data
            
        except Exception as e:
            print(f"Error getting patient profile for {client_id}: {e}")
            return None
    
    def get_patient_enrollment(self, client_id: str) -> Optional[Dict]:
        """
        Extract patient enrollment data for Klaviyo.
        
        Args:
            client_id: The client record ID
            
        Returns:
            Dict containing enrollment data or None if not found
        """
        try:
            # Get client basic info
            client = db.session.query(ClientRecord).filter_by(id=client_id).first()
            if not client:
                return None
            
            # Get first order to determine enrollment
            first_order = db.session.query(Order).filter_by(
                client_record_id=client_id
            ).order_by(Order.order_date.asc()).first()
            
            # Get client packages
            client_packages = db.session.query(PbClientPackage).options(
                joinedload(PbClientPackage.pb_package).joinedload(PbPackage.packages)
            ).filter_by(client_record_id=client_id).all()
            
            enrollment_data = {
                'patient_id': client_id,
                'enrollment_date': client.date_created.isoformat() if client.date_created else None,
                'medications_enrolled': [],
                'packages_enrolled': [],
                'first_order_date': first_order.order_date.isoformat() if first_order else None
            }
            
            # Add medication from first order
            if first_order:
                enrollment_data['medications_enrolled'].append({
                    'medication': first_order.medication,
                    'initial_dose': first_order.initial_dose,
                    'vial_size': first_order.vial_size,
                    'order_date': first_order.order_date.isoformat()
                })
            
            # Add package information
            for client_package in client_packages:
                if client_package.pb_package and client_package.pb_package.packages:
                    for package in client_package.pb_package.packages:
                        enrollment_data['packages_enrolled'].append({
                            'package_name': client_package.name,
                            'service_type': package.service_type,
                            'medication': package.medication,
                            'plan': package.plan,
                            'discount': package.discount,
                            'enrollment_date': client_package.date_created.isoformat() if client_package.date_created else None,
                            'is_subscription': client_package.is_subscription,
                            'is_ongoing': client_package.is_ongoing
                        })
            
            return enrollment_data
            
        except Exception as e:
            print(f"Error getting patient enrollment for {client_id}: {e}")
            return None
    
    def get_patient_forms(self, client_id: str) -> List[Dict]:
        """
        Extract patient forms data for Klaviyo.
        
        Args:
            client_id: The client record ID
            
        Returns:
            List of dicts containing form data
        """
        try:
            forms = db.session.query(FormRequest).filter_by(
                client_record_id=client_id
            ).order_by(desc(FormRequest.created_at)).all()
            
            forms_data = []
            for form in forms:
                form_data = {
                    'form_id': str(form.id),
                    'form_request_id': form.form_id,
                    'status': form.status,
                    'created_at': form.created_at.isoformat() if form.created_at else None,
                    'completed_at': form.completed_at.isoformat() if form.completed_at else None,
                    'submitted': form.submitted,
                    'form_type': form.form_type,
                    'pharmacy': form.pharmacy,
                    'medication': form.medication
                }
                
                # Add form request data if available
                if hasattr(form, 'form_request_data') and form.form_request_data:
                    form_data['form_data'] = form.form_request_data
                
                forms_data.append(form_data)
            
            return forms_data
            
        except Exception as e:
            print(f"Error getting patient forms for {client_id}: {e}")
            return []
    
    def get_patient_payments(self, client_id: str) -> List[Dict]:
        """
        Extract patient payment history for Klaviyo.
        
        Args:
            client_id: The client record ID
            
        Returns:
            List of dicts containing payment data
        """
        try:
            invoices = db.session.query(PbInvoice).filter_by(
                client_record_id=client_id
            ).order_by(desc(PbInvoice.date_created)).all()
            
            payments_data = []
            for invoice in invoices:
                payment_data = {
                    'invoice_id': str(invoice.id),
                    'pb_invoice_id': invoice.pb_invoice_id,
                    'status': invoice.status,
                    'amount': self._extract_amount_from_metadata(invoice.pb_invoice_metadata),
                    'payment_date': invoice.date_created.isoformat() if invoice.date_created else None,
                    'date_modified': invoice.date_modified.isoformat() if invoice.date_modified else None,
                    'refunded': invoice.refunded,
                    'refunded_amount': invoice.refunded_amount,
                    'system_generated': invoice.system_generated,
                    'invoice_number': invoice.invoice_number,
                    'ic_status': invoice.ic_status,
                    'vf_status': invoice.vf_status
                }
                
                # Add metadata if available
                if invoice.pb_invoice_metadata:
                    payment_data['invoice_metadata'] = invoice.pb_invoice_metadata
                
                # Add reminder metadata if available
                if invoice.reminder_metadata:
                    payment_data['reminder_data'] = invoice.reminder_metadata
                
                payments_data.append(payment_data)
            
            return payments_data
            
        except Exception as e:
            print(f"Error getting patient payments for {client_id}: {e}")
            return []
    
    def get_invoice_engagement(self, client_id: str) -> List[Dict]:
        """
        Extract invoice engagement data for Klaviyo.
        
        Args:
            client_id: The client record ID
            
        Returns:
            List of dicts containing invoice engagement data
        """
        try:
            invoices = db.session.query(PbInvoice).filter_by(
                client_record_id=client_id
            ).order_by(desc(PbInvoice.date_created)).all()
            
            engagement_data = []
            for invoice in invoices:
                engagement_item = {
                    'invoice_id': str(invoice.id),
                    'pb_invoice_id': invoice.pb_invoice_id,
                    'invoice_received_date': invoice.date_created.isoformat() if invoice.date_created else None,
                    'status': invoice.status,
                    'deadline_date': self._extract_deadline_from_metadata(invoice.pb_invoice_metadata),
                    'engagement_status': self._determine_engagement_status(invoice),
                    'reminder_sent': bool(invoice.reminder_metadata),
                }
                
                # Extract engagement details from metadata
                if invoice.pb_invoice_metadata:
                    engagement_item.update(self._extract_engagement_from_metadata(invoice.pb_invoice_metadata))
                
                # TODO: Add actual email tracking fields when implemented
                # engagement_item['opened_at'] = invoice.opened_at
                # engagement_item['clicked_at'] = invoice.clicked_at
                # engagement_item['email_sent_at'] = invoice.email_sent_at
                
                engagement_data.append(engagement_item)
            
            return engagement_data
            
        except Exception as e:
            print(f"Error getting invoice engagement for {client_id}: {e}")
            return []
    
    def get_all_patient_data(self, client_id: str) -> Dict:
        """
        Get comprehensive patient data for Klaviyo.
        
        Args:
            client_id: The client record ID
            
        Returns:
            Dict containing all patient data
        """
        try:
            return {
                'profile': self.get_patient_profile(client_id),
                'enrollment': self.get_patient_enrollment(client_id),
                'forms': self.get_patient_forms(client_id),
                'payments': self.get_patient_payments(client_id),
                'invoice_engagement': self.get_invoice_engagement(client_id),
                'sync_timestamp': datetime.utcnow().isoformat()
            }
        except Exception as e:
            print(f"Error getting all patient data for {client_id}: {e}")
            return {}
    
    # Private helper methods
    
    def _extract_address_from_profile(self, profile_data: Dict) -> Optional[str]:
        """Extract address information from profile JSON."""
        if not profile_data:
            return None
        
        # Try common address field patterns
        address_fields = ['address', 'street_address', 'Address', 'home_address']
        for field in address_fields:
            if field in profile_data:
                return profile_data[field]
        
        # Try to build address from components
        components = []
        if 'street' in profile_data:
            components.append(profile_data['street'])
        if 'city' in profile_data:
            components.append(profile_data['city'])
        if 'state' in profile_data:
            components.append(profile_data['state'])
        if 'zip' in profile_data or 'zipcode' in profile_data:
            components.append(profile_data.get('zip', profile_data.get('zipcode')))
        
        return ', '.join(components) if components else None
    
    def _extract_amount_from_metadata(self, metadata: Dict) -> Optional[float]:
        """Extract payment amount from invoice metadata."""
        if not metadata:
            return None
        
        # Try common amount field patterns
        amount_fields = ['amount', 'total', 'price', 'invoice_amount', 'total_amount']
        for field in amount_fields:
            if field in metadata:
                try:
                    return float(metadata[field])
                except (ValueError, TypeError):
                    continue
        
        return None
    
    def _extract_deadline_from_metadata(self, metadata: Dict) -> Optional[str]:
        """Extract deadline date from invoice metadata."""
        if not metadata:
            return None
        
        # Try common deadline field patterns
        deadline_fields = ['deadline', 'due_date', 'payment_due', 'deadline_date']
        for field in deadline_fields:
            if field in metadata:
                deadline = metadata[field]
                if isinstance(deadline, str):
                    return deadline
                elif hasattr(deadline, 'isoformat'):
                    return deadline.isoformat()
        
        return None
    
    def _determine_engagement_status(self, invoice) -> str:
        """Determine engagement status based on invoice data."""
        if invoice.status == 'paid':
            return 'paid'
        elif invoice.reminder_metadata:
            return 'reminded'
        elif invoice.status in ['sent', 'delivered']:
            return 'sent'
        else:
            return 'pending'
    
    def _extract_engagement_from_metadata(self, metadata: Dict) -> Dict:
        """Extract engagement details from metadata."""
        engagement = {}
        
        # Extract common engagement fields
        if 'sent_date' in metadata:
            engagement['sent_date'] = metadata['sent_date']
        if 'delivered_date' in metadata:
            engagement['delivered_date'] = metadata['delivered_date']
        if 'opened_date' in metadata:
            engagement['opened_date'] = metadata['opened_date']
        if 'clicked_date' in metadata:
            engagement['clicked_date'] = metadata['clicked_date']
        
        return engagement