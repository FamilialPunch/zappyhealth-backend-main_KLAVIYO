from flask import Flask, jsonify, request
from datetime import datetime
from db import session
from models import Patient
from klaviyo_client import get_klaviyo_client

app = Flask(__name__)

@app.route("/ping")
def ping():
    return {"status": "ok"}

@app.route("/patients/<int:patient_id>/profile")
def patient_profile(patient_id):
    patient = session.query(Patient).get(patient_id)
    if not patient:
        return jsonify({"error": "Patient not found"}), 404
    
    return jsonify({
        "id": patient.id,
        "name": patient.name,
        "address": patient.address,
        "enrolled_date": patient.enrolled_date.isoformat()
    })

@app.route("/klaviyo/sync/patient/<int:patient_id>", methods=["POST"])
def sync_patient_to_klaviyo(patient_id):
    """
    Sync a specific patient to Klaviyo
    """
    patient = session.query(Patient).get(patient_id)
    if not patient:
        return jsonify({"error": "Patient not found"}), 404
    
    klaviyo_client = get_klaviyo_client()
    if not klaviyo_client:
        return jsonify({"error": "Klaviyo client not configured"}), 500
    
    # Get additional data from request body if provided
    request_data = request.get_json() or {}
    
    # Prepare patient data for Klaviyo
    patient_data = {
        "id": patient.id,
        "first_name": patient.name.split()[0] if patient.name else "",
        "last_name": " ".join(patient.name.split()[1:]) if patient.name and len(patient.name.split()) > 1 else "",
        "email": request_data.get("email"),  # Email must be provided in request
        "phone": request_data.get("phone"),
        "address": patient.address,
        "enrolled_date": patient.enrolled_date.isoformat() if patient.enrolled_date else None,
        "sync_timestamp": datetime.now().isoformat()
    }
    
    result = klaviyo_client.sync_patient_enrollment(patient_data)
    
    return jsonify({
        "message": "Patient synced to Klaviyo",
        "patient_id": patient_id,
        "sync_result": result
    })

@app.route("/klaviyo/sync/all-patients", methods=["POST"])
def sync_all_patients_to_klaviyo():
    """
    Sync all patients to Klaviyo (use with caution for large datasets)
    """
    klaviyo_client = get_klaviyo_client()
    if not klaviyo_client:
        return jsonify({"error": "Klaviyo client not configured"}), 500
    
    patients = session.query(Patient).all()
    
    results = []
    for patient in patients:
        # You'll need to provide email/phone data somehow - this is a placeholder
        patient_data = {
            "id": patient.id,
            "first_name": patient.name.split()[0] if patient.name else "",
            "last_name": " ".join(patient.name.split()[1:]) if patient.name and len(patient.name.split()) > 1 else "",
            "email": f"patient{patient.id}@example.com",  # Placeholder - replace with actual email
            "address": patient.address,
            "enrolled_date": patient.enrolled_date.isoformat() if patient.enrolled_date else None,
            "sync_timestamp": datetime.now().isoformat()
        }
        
        result = klaviyo_client.sync_patient_enrollment(patient_data)
        results.append({
            "patient_id": patient.id,
            "sync_result": result
        })
    
    return jsonify({
        "message": f"Synced {len(patients)} patients to Klaviyo",
        "results": results
    })

@app.route("/klaviyo/event/track", methods=["POST"])
def track_patient_event():
    """
    Track a custom patient event in Klaviyo
    """
    klaviyo_client = get_klaviyo_client()
    if not klaviyo_client:
        return jsonify({"error": "Klaviyo client not configured"}), 500
    
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    event_name = data.get("event_name")
    patient_data = data.get("patient_data", {})
    event_properties = data.get("event_properties", {})
    
    if not event_name or not patient_data.get("email"):
        return jsonify({"error": "event_name and patient email are required"}), 400
    
    result = klaviyo_client.track_patient_event(event_name, patient_data, event_properties)
    
    return jsonify({
        "message": "Event tracked in Klaviyo",
        "event_name": event_name,
        "result": result
    })

if __name__ == "__main__":
    app.run(debug=True, port=5000)
