import logging
from flask import Blueprint, jsonify
from app.models import Category
from app.database import db
from sqlalchemy import exc
import bcrypt
from sqlalchemy.exc import SQLAlchemyError
from app.helpers.login_helper import token_required, api_key_required

categories_routes = Blueprint('categories_routes', __name__)
logger = logging.getLogger(__name__)

@categories_routes.route('/categories', methods=['GET'])
@api_key_required
@token_required
def get_categories(current_user):
    try:
        categories = Category.query.all()
        categories_json = [record.to_dict() for record in categories]

        return jsonify(categories_json), 200
    except exc.SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error retrieving categories: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving clients: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500