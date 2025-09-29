import logging
import bcrypt
from flask import Blueprint, jsonify, request, url_for

from app.database import db
from app.models import User
from sqlalchemy.exc import SQLAlchemyError
from app.helpers.login_helper import token_required, api_key_required

user_routes = Blueprint('user_routes', __name__)
logger = logging.getLogger(__name__)



@user_routes.route('/users/logged-in', methods=['GET'])
@api_key_required
@token_required
def get_current_user(current_user):
    try:
        return jsonify(current_user.to_dict()), 200
    except Exception as e:
        logger.error(f"Error retrieving user: {str(e)}")
        return jsonify({"error": "Error retrieving user."}), 500


@user_routes.route('/users/<uuid:user_id>', methods=['GET'])
@api_key_required
@token_required
def get_single_user(current_user, user_id):
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({"error": "User not found"}), 404
        return jsonify(user.to_dict()), 200
    except Exception as e:
        logger.error(f"Error retrieving user: {str(e)}")
        return jsonify({"error": "Error retrieving user."}), 500

# @user_routes.route('/users/<uuid:user_id>', methods=['DELETE'])
# @api_key_required
# @token_required
# def delete_user(current_user, user_id):
#     try:
#         user = User.query.get(user_id)
#         if not user:
#             return jsonify({"error": "User not found"}), 404
        
#         db.session.delete(user)
#         db.session.commit()
#         return jsonify({"message": "User deleted successfully"}), 200
#     except SQLAlchemyError as e:
#         db.session.rollback()
#         logger.error(f"Error deleting user: {str(e)}")
#         return jsonify({"error": "Error deleting user."}), 500

@user_routes.route('/users/<uuid:user_id>', methods=['PUT'])
@api_key_required
@token_required
def update_user(current_user, user_id):
    data = request.get_json()
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({"error": "User not found"}), 404
        if 'first_name' in data:
            user.first_name = data['first_name']
        if 'last_name' in data:
            user.last_name = data['last_name']
        if 'email' in data:
            user.email = data['email']
        if 'phone_number' in data:
            user.phone_number = data['phone_number']
        if 'role' in data:
            user.role = data['role']
        if 'is_assistant' in data:
            user.is_assistant = data['is_assistant']
        if 'password' in data:
            salt = bcrypt.gensalt()
            hashed_password = bcrypt.hashpw(data['password'].encode('utf-8'), salt)
            user.password = hashed_password.decode('utf-8')

        db.session.commit()
        db.session.close()
        return jsonify({"message": "User updated successfully"}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Error updating user: {str(e)}")
        return jsonify({"error": "Error updating user."}), 500

# @user_routes.route('/users', methods=['POST'])
# @api_key_required
# @token_required
# def create_user(current_user):
#     data = request.get_json()
#     try:
#         user = User(
#             user_name=data.get('user_name'),
#             first_name=data.get('first_name'),
#             last_name=data.get('last_name'),
#             email=data.get('email'),
#             password=data.get('password'),  # Remember to hash in production
#             phone_number=data.get('phone_number'),
#             activation_status=data.get('activation_status'),
#             pb_consultant_id=data.get('pb_consultant_id'),
#             role=data.get('role'),
#             is_owner=data.get('is_owner', False),
#             is_practitioner=data.get('is_practitioner', False),
#             is_assistant=data.get('is_assistant', False)
#         )

#         db.session.add(user)
#         db.session.commit()
#         return jsonify({"message": "User created successfully", "user": user.to_dict()}), 201
#     except SQLAlchemyError as e:
#         db.session.rollback()
#         logger.error(f"Error creating user: {str(e)}")
#         return jsonify({"error": "Error creating user."}), 500

@user_routes.route('/users', methods=['GET'])
@api_key_required
@token_required
def get_users(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        search_text = request.args.get('search_text', '').strip()

        query = User.query

        if search_text:
            query = query.filter(User.first_name.ilike(f'%{search_text}%') | 
                                 User.last_name.ilike(f'%{search_text}%') |
                                 User.user_name.ilike(f'%{search_text}%'))

        users = query.paginate(page=page, per_page=per_page)

        users_json = [user.to_dict() for user in users.items]

        pagination_data = {
            "total_count": users.total,
            "page": page,
            "per_page": per_page,
            "total_pages": users.pages,
            "prev_page": url_for('user_routes.get_users', page=users.prev_num, per_page=per_page) if users.has_prev else None,
            "next_page": url_for('user_routes.get_users', page=users.next_num, per_page=per_page) if users.has_next else None,
        }

        response_data = {
            "users": users_json,
            "pagination": pagination_data
        }

        return jsonify(response_data), 200
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error retrieving users: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving users: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500
