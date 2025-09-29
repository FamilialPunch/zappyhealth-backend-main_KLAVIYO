import os
import jwt
import hmac
import hashlib
from functools import wraps
from flask import request, jsonify, abort
from datetime import datetime, timedelta

from app.models import ClientRecord

SECRET_KEY = os.getenv('SECRET_KEY')
SECRET_API_KEY = os.getenv('SECRET_API_KEY')


# -----------------------------
# JWT Token Creation
# -----------------------------
def create_patient_jwt_token(client_id, email):
    """
    Creates a JWT token for a patient (ClientRecord)
    """
    payload = {
        'client_id': str(client_id),
        'email': email,
        'exp': datetime.utcnow() + timedelta(days=365)  # 1 year expiration
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm='HS256')
    return token


# -----------------------------
# JWT Decorator
# -----------------------------
def patient_token_required(f):
    """
    Decorator to protect endpoints using patient JWT
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = None
        if 'Authorization' in request.headers:
            parts = request.headers['Authorization'].split(" ")
            if len(parts) == 2 and parts[0].lower() == "bearer":
                token = parts[1]

        if not token:
            return jsonify({'message': 'Token is missing!'}), 403

        try:
            data = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            client_id = data.get('client_id')
            current_patient = ClientRecord.query.get(client_id)
            if not current_patient:
                return jsonify({'message': 'Patient not found!'}), 404
        except jwt.ExpiredSignatureError:
            return jsonify({'message': 'Token has expired!'}), 403
        except jwt.InvalidTokenError:
            return jsonify({'message': 'Invalid token!'}), 403

        return f(current_patient, *args, **kwargs)

    return decorated_function


# -----------------------------
# API Key Decorator
# -----------------------------
def patient_api_key_required(f):
    """
    Protect endpoints using API key header
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key1 = request.headers.get('X-API-KEY')
        api_key2 = request.headers.get('Authorization')

        if api_key1 != SECRET_API_KEY and api_key2 != SECRET_API_KEY:
            return jsonify({"message": "Unauthorized Request"}), 401

        return f(*args, **kwargs)

    return decorated_function