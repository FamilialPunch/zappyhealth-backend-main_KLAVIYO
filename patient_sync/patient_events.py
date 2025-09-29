"""
Patient Event Tracking Utilities for Klaviyo Integration
"""
from datetime import datetime
from klaviyo_client import get_klaviyo_client

class PatientEventTracker:
    def __init__(self):
        self.klaviyo_client = get_klaviyo_client()
    
    def track_enrollment(self, patient_data):
        """Track when a patient enrolls"""
        if not self.klaviyo_client:
            return {"error": "Klaviyo client not available"}
        
        event_properties = {
            "enrollment_date": patient_data.get('enrolled_date'),
            "patient_address": patient_data.get('address'),
            "enrollment_source": "zappyhealth_backend"
        }
        
        return self.klaviyo_client.track_patient_event(
            "Patient Enrolled", 
            patient_data, 
            event_properties
        )
    
    def track_order_placed(self, patient_data, order_data):
        """Track when a patient places an order"""
        if not self.klaviyo_client:
            return {"error": "Klaviyo client not available"}
        
        event_properties = {
            "order_id": order_data.get('order_id'),
            "order_total": order_data.get('total'),
            "order_date": order_data.get('order_date'),
            "items": order_data.get('items', [])
        }
        
        return self.klaviyo_client.track_patient_event(
            "Order Placed", 
            patient_data, 
            event_properties
        )
    
    def track_prescription_refill(self, patient_data, prescription_data):
        """Track prescription refill events"""
        if not self.klaviyo_client:
            return {"error": "Klaviyo client not available"}
        
        event_properties = {
            "prescription_id": prescription_data.get('prescription_id'),
            "medication_name": prescription_data.get('medication_name'),
            "refill_date": prescription_data.get('refill_date'),
            "pharmacy": prescription_data.get('pharmacy')
        }
        
        return self.klaviyo_client.track_patient_event(
            "Prescription Refilled", 
            patient_data, 
            event_properties
        )
    
    def track_appointment_scheduled(self, patient_data, appointment_data):
        """Track when appointments are scheduled"""
        if not self.klaviyo_client:
            return {"error": "Klaviyo client not available"}
        
        event_properties = {
            "appointment_id": appointment_data.get('appointment_id'),
            "appointment_date": appointment_data.get('appointment_date'),
            "appointment_type": appointment_data.get('appointment_type'),
            "provider": appointment_data.get('provider')
        }
        
        return self.klaviyo_client.track_patient_event(
            "Appointment Scheduled", 
            patient_data, 
            event_properties
        )
    
    def track_form_submission(self, patient_data, form_data):
        """Track form submissions"""
        if not self.klaviyo_client:
            return {"error": "Klaviyo client not available"}
        
        event_properties = {
            "form_name": form_data.get('form_name'),
            "form_id": form_data.get('form_id'),
            "submission_date": form_data.get('submission_date'),
            "form_data": form_data.get('form_fields', {})
        }
        
        return self.klaviyo_client.track_patient_event(
            "Form Submitted", 
            patient_data, 
            event_properties
        )

def create_patient_data_from_db(patient, email=None, phone=None):
    """
    Helper function to convert database patient object to Klaviyo format
    """
    return {
        "id": patient.id,
        "email": email,  # Must be provided separately
        "phone": phone,  # Optional
        "first_name": patient.name.split()[0] if patient.name else "",
        "last_name": " ".join(patient.name.split()[1:]) if patient.name and len(patient.name.split()) > 1 else "",
        "address": patient.address,
        "enrolled_date": patient.enrolled_date.isoformat() if patient.enrolled_date else None,
    }