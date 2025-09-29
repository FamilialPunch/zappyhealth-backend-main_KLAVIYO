import os
import jwt
import hmac
import base64
import hashlib
import datetime
from app.models import User
from functools import wraps
from flask import request, jsonify, abort

SECRET_KEY = os.getenv('SECRET_KEY')
SECRET_API_KEY = os.getenv('SECRET_API_KEY')
INTERCOM_CLIENT_SECRET = os.getenv("INTERCOM_APP_CLIENT_SECRET")

def create_jwt_token(user_id, email):
	return jwt.encode({'user_id': str(user_id), 'email': email, 'exp': datetime.datetime.utcnow() + datetime.timedelta(days=365)}, SECRET_KEY, algorithm='HS256')

def token_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = None
        if 'Authorization' in request.headers:
            token = request.headers['Authorization'].split(" ")[1]  # Extract the token

        if not token:
            return jsonify({'message': 'Token is missing!'}), 403

        try:
            data = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            current_user_id = data['user_id']
            current_user = User.query.get(current_user_id)
        except jwt.ExpiredSignatureError:
            return jsonify({'message': 'Token has expired!'}), 403
        except jwt.InvalidTokenError:
            return jsonify({'message': 'Invalid token!'}), 403

        return f(current_user, *args, **kwargs)

    return decorated_function

def api_key_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key1 = request.headers.get('X-API-KEY')
        api_key2 = request.headers.get('Authorization')
        
        if api_key1 != SECRET_API_KEY and api_key2 != SECRET_API_KEY:
            return jsonify({"message": "Unauthorized Request"}), 401

        return f(*args, **kwargs)
    
    return decorated_function

def intercom_signature_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        body = request.get_data(cache=False, as_text=False)
        signature = request.headers.get("X-Body-Signature", "")

        expected = hmac.new(
            INTERCOM_CLIENT_SECRET.encode("utf-8"),
            body,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(signature.lower(), expected.lower()):
            abort(403, "Invalid Intercom signature")

        return f(*args, **kwargs)
    return decorated_function