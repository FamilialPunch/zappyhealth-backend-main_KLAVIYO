"""
Test script for the Flask backend and Klaviyo integration
"""
import requests
import json

# Base URL for your Flask app
BASE_URL = "http://localhost:5000"

def test_ping():
    """Test basic Flask connectivity"""
    try:
        response = requests.get(f"{BASE_URL}/ping")
        print(f"Ping test: {response.status_code} - {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"Ping test failed: {e}")
        return False

def test_patient_profile(patient_id=1):
    """Test patient profile endpoint"""
    try:
        response = requests.get(f"{BASE_URL}/patients/{patient_id}/profile")
        print(f"Patient profile test: {response.status_code}")
        if response.status_code == 200:
            print(f"Patient data: {response.json()}")
        else:
            print(f"Error: {response.text}")
        return response.status_code == 200
    except Exception as e:
        print(f"Patient profile test failed: {e}")
        return False

def test_klaviyo_event_tracking():
    """Test Klaviyo event tracking endpoint"""
    try:
        test_data = {
            "event_name": "Test Event",
            "patient_data": {
                "id": 1,
                "email": "test@example.com",
                "first_name": "Test",
                "last_name": "Patient"
            },
            "event_properties": {
                "test_property": "test_value",
                "timestamp": "2025-09-29T21:00:00Z"
            }
        }
        
        response = requests.post(
            f"{BASE_URL}/klaviyo/event/track",
            json=test_data,
            headers={"Content-Type": "application/json"}
        )
        
        print(f"Klaviyo event tracking test: {response.status_code}")
        print(f"Response: {response.text}")
        return response.status_code == 200
    except Exception as e:
        print(f"Klaviyo event tracking test failed: {e}")
        return False

def test_patient_sync(patient_id=1):
    """Test patient sync to Klaviyo"""
    try:
        test_data = {
            "email": "test@example.com",
            "phone": "+1234567890"
        }
        
        response = requests.post(
            f"{BASE_URL}/klaviyo/sync/patient/{patient_id}",
            json=test_data,
            headers={"Content-Type": "application/json"}
        )
        
        print(f"Patient sync test: {response.status_code}")
        print(f"Response: {response.text}")
        return response.status_code == 200
    except Exception as e:
        print(f"Patient sync test failed: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Testing Flask Backend for Klaviyo Integration")
    print("=" * 50)
    
    print("\n1. Testing basic connectivity...")
    ping_success = test_ping()
    
    if ping_success:
        print("\n2. Testing patient profile endpoint...")
        test_patient_profile()
        
        print("\n3. Testing Klaviyo event tracking...")
        test_klaviyo_event_tracking()
        
        print("\n4. Testing patient sync to Klaviyo...")
        test_patient_sync()
    
    print("\n" + "=" * 50)
    print("Test completed! Make sure your Flask app is running on port 5000")
    print("To start the app: python app.py")