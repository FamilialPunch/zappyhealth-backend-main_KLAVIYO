import os
import logging
import urllib.parse
from flask import Blueprint, jsonify, request, session, redirect
from app.models import User
from app.database import db
from datetime import datetime
import bcrypt
from sqlalchemy.exc import SQLAlchemyError

from app.helpers.login_helper import create_jwt_token, api_key_required
from app.helpers.users_helper import find_user
from app.services.go_high_level_service import get_oauth_token
auth_routes = Blueprint('auth_routes', __name__)
logger = logging.getLogger(__name__)

client_id = os.getenv("GO_HIGH_LEVEL_CLIENT_ID")
redirect_uri = os.getenv("GO_HIGH_LEVEL_REDIRECT_URI")
scopes = os.getenv("GO_HIGH_LEVEL_SCOPES")
auth_url = os.getenv("GO_HIGH_LEVEL_AUTH_URL")

@auth_routes.route('/go-high-level', methods=["GET"])
@api_key_required
def go_high_level_auth():
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": scopes
    }

    full_auth_url = f"{auth_url}?{urllib.parse.urlencode(params)}"
    return full_auth_url #redirect(full_auth_url)

@auth_routes.route('/auth_code', methods=["GET"])
def go_high_level_auth_code():
    auth_code = request.args.get('code')
    get_oauth_token(auth_code)
    return jsonify({"message": "Saved successfully"}), 200

@auth_routes.route('/signup', methods=["POST"])
@api_key_required
def signup():
    data = request.get_json()
    user_name = data.get('user_name')
    first_name = data.get('first_name')
    last_name = data.get('last_name')
    email = data.get('email')
    password = data.get('password')
    phone_number = data.get('phone_number')

    if not email or not password:
        return jsonify({"message": "Email and password are required."}), 400

    if find_user(user_name=user_name, email=email):
        return jsonify({"message": "Choose another email and user name."}), 404

    salt = bcrypt.gensalt()
    hashed_password = bcrypt.hashpw(password.encode('utf-8'), salt)

    new_user = User(
        user_name=user_name,
        first_name=first_name,
        last_name=last_name,
        email=email,
        password=hashed_password.decode('utf-8'),
        phone_number=phone_number
    )

    try:
        db.session.add(new_user)
        db.session.commit()
        return jsonify({"message": "User created successfully.", "token": create_jwt_token(new_user.id, new_user.email) }), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"message": "Error creating user", "error": str(e)}), 500


@auth_routes.route('/login', methods=["POST"])
@api_key_required
def login():
    data = request.get_json()
    user = User.query.filter_by(email=data['email']).first()

    if user and bcrypt.checkpw(data['password'].encode('utf-8'), user.password.encode('utf-8')):
        session['user_id'] = user.id
        return jsonify({"message": "User logged in successfully.", "token": create_jwt_token(user.id, user.email), "user": user.to_dict() }), 200
    else:
        return jsonify({'error': [{"msg":"Invalid username or password. Please try again.", "loc": ["Login Failed"]}]}), 401
