import os
from klaviyo_api import KlaviyoAPI
from dotenv import load_dotenv
import json

load_dotenv()

class KlaviyoClient:
    def __init__(self):
        self.api_key = os.getenv('KLAVIYO_API_KEY')
        if not self.api_key:
            raise ValueError("KLAVIYO_API_KEY not found in environment variables")
        
        self.klaviyo = KlaviyoAPI(self.api_key)
    
    def create_or_update_profile(self, patient_data):
        """
        Create or update a patient profile in Klaviyo
        """
        try:
            profile_data = {
                "data": {
                    "type": "profile",
                    "attributes": {
                        "email": patient_data.get('email'),
                        "phone_number": patient_data.get('phone'),
                        "first_name": patient_data.get('first_name'),
                        "last_name": patient_data.get('last_name'),
                        "properties": {
                            "patient_id": patient_data.get('id'),
                            "address": patient_data.get('address'),
                            "enrolled_date": patient_data.get('enrolled_date'),
                            "sync_source": "zappyhealth_backend"
                        }
                    }
                }
            }
            
            response = self.klaviyo.Profiles.create_profile(profile_data)
            return response
        except Exception as e:
            print(f"Error creating/updating Klaviyo profile: {e}")
            return None
    
    def track_patient_event(self, event_name, patient_data, event_properties=None):
        """
        Track a patient event in Klaviyo
        """
        try:
            event_data = {
                "data": {
                    "type": "event",
                    "attributes": {
                        "metric": {
                            "data": {
                                "type": "metric",
                                "attributes": {
                                    "name": event_name
                                }
                            }
                        },
                        "profile": {
                            "data": {
                                "type": "profile",
                                "attributes": {
                                    "email": patient_data.get('email'),
                                    "properties": {
                                        "patient_id": patient_data.get('id')
                                    }
                                }
                            }
                        },
                        "properties": event_properties or {}
                    }
                }
            }
            
            response = self.klaviyo.Events.create_event(event_data)
            return response
        except Exception as e:
            print(f"Error tracking Klaviyo event: {e}")
            return None
    
    def sync_patient_enrollment(self, patient_data):
        """
        Sync patient enrollment event to Klaviyo
        """
        # First create/update the profile
        profile_result = self.create_or_update_profile(patient_data)
        
        # Then track the enrollment event
        event_properties = {
            "enrollment_date": patient_data.get('enrolled_date'),
            "patient_address": patient_data.get('address'),
            "sync_timestamp": patient_data.get('sync_timestamp')
        }
        
        event_result = self.track_patient_event(
            "Patient Enrolled", 
            patient_data, 
            event_properties
        )
        
        return {
            "profile_sync": profile_result,
            "event_sync": event_result
        }

# Initialize the client (will be used in app.py)
def get_klaviyo_client():
    try:
        return KlaviyoClient()
    except ValueError as e:
        print(f"Klaviyo client initialization failed: {e}")
        return None