import logging
from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
import secrets

from app.models import ClientRecord
from app.database import db
from app.helpers.patient_auth_helper import (
    patient_token_required,
    patient_api_key_required,
    create_patient_jwt_token
)
from app.workers.email_worker import send_password_reset_email

logger = logging.getLogger(__name__)
patient_auth_routes = Blueprint('patient_auth_routes', __name__)


# -----------------------
# Login - Returns JWT
# -----------------------
@patient_auth_routes.route('/auth/login', methods=['POST'])
@patient_api_key_required
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return jsonify({"error": "Email and password required"}), 400

    patient = ClientRecord.query.filter_by(email=email).first()
    if not patient or not patient.check_password(password):
        return jsonify({"error": "Invalid credentials"}), 401

    if not patient.email_confirmed:
        return jsonify({"error": "Email not confirmed"}), 403

    access_token = create_patient_jwt_token(patient.id, patient.email)

    return jsonify({
        "access_token": access_token,
        "patient": {
            "id": patient.id,
            "email": patient.email,
            "first_name": patient.first_name,
            "last_name": patient.last_name,
            "is_active": patient.is_active,
            "email_confirmed": patient.email_confirmed
        }
    }), 200


# -----------------------
# Get Current Patient Info
# -----------------------
@patient_auth_routes.route('/auth/me', methods=['GET'])
@patient_api_key_required
@patient_token_required
def get_current_patient(current_patient):
    return jsonify({"patient": current_patient.to_dict()}), 200


# -----------------------
# Forgot Password - Sends OTP / Reset Token
# -----------------------
@patient_auth_routes.route('/auth/forgot-password', methods=['POST'])
@patient_api_key_required
def forgot_password():
    data = request.get_json()
    email = data.get('email')

    if not email:
        return jsonify({"error": "Email required"}), 400

    patient = ClientRecord.query.filter_by(email=email).first()
    if not patient:
        return jsonify({"error": "Patient not found"}), 404

    token = secrets.token_urlsafe(16)
    patient.password_reset_token = token
    patient.password_reset_expiry = datetime.utcnow() + timedelta(minutes=30)
    db.session.commit()

    placeholders = {
        "reset_token": token,
        "email": patient.email,
        "first_name": patient.first_name
    }
    # Send password reset email (implement in your helper)
    send_password_reset_email(patient.id, patient.email, placeholders)

    return jsonify({"message": "Password reset email sent", "reset_token": token}), 200


# -----------------------
# Reset Password
# -----------------------
@patient_auth_routes.route('/auth/reset-password', methods=['POST'])
@patient_api_key_required
def reset_password():
    data = request.get_json()
    token = data.get('token')
    new_password = data.get('password')

    if not token or not new_password:
        return jsonify({"error": "Token and new password required"}), 400

    patient = ClientRecord.query.filter_by(password_reset_token=token).first()
    if not patient or datetime.utcnow() > patient.password_reset_expiry:
        return jsonify({"error": "Invalid or expired token"}), 400

    patient.set_password(new_password)
    patient.password_reset_token = None
    patient.password_reset_expiry = None
    db.session.commit()

    return jsonify({"message": "Password reset successfully"}), 200