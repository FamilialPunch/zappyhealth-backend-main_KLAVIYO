import logging
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import or_

from app.database import db
from app.models import PbClientPackage
from app.helpers.login_helper import token_required, api_key_required

pb_client_package_routes = Blueprint('pb_client_package_routes', __name__)
logger = logging.getLogger(__name__)

@pb_client_package_routes.route('/pb-client-packages', methods=['POST'])
@api_key_required
@token_required
def create_pb_client_package(current_user):
    data = request.get_json()
    try:
        pb_client_package = PbClientPackage(
            pb_client_package_id=data['pb_client_package_id'],
            name=data.get('name'),
            payment_status=data.get('payment_status'),
            confirmation_status=data.get('confirmation_status'),
            hasSessionHistory=data.get('hasSessionHistory', False),
            is_subscription=data.get('is_subscription', False),
            cancellable=data.get('cancellable', False),
            confirmed=data.get('confirmed', False),
            is_ongoing=data.get('is_ongoing', False),
            pb_client_meta_data=data.get('pb_client_meta_data', {}),
            user_id=data.get('user_id'),
            client_record_id=data.get('client_record_id'),
            pb_package_id=data.get('pb_package_id')
        )
        
        db.session.add(pb_client_package)
        db.session.commit()
        return jsonify({"message": "PbClientPackage created successfully", "pb_client_package": pb_client_package.to_dict()}), 201
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error creating PbClientPackage: {str(e)}")
        return jsonify({"error": "Database Error"}), 500

@pb_client_package_routes.route('/pb-client-packages/<uuid:pb_client_package_id>', methods=['GET'])
@api_key_required
@token_required
def get_pb_client_package(current_user, pb_client_package_id):
    try:
        # Query the PbClientPackage by its ID
        pb_client_package = PbClientPackage.query.get(pb_client_package_id)
        if not pb_client_package:
            return jsonify({"error": "PbClientPackage not found"}), 404
        
        return jsonify(pb_client_package.to_dict()), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error retrieving PbClientPackage: {str(e)}")
        return jsonify({"error": "Database Error"}), 500

@pb_client_package_routes.route('/pb-client-packages/<uuid:pb_client_package_id>', methods=['PUT'])
@api_key_required
@token_required
def update_pb_client_package(current_user, pb_client_package_id):
    data = request.get_json()
    try:
        pb_client_package = PbClientPackage.query.get(pb_client_package_id)
        if not pb_client_package:
            return jsonify({"error": "PbClientPackage not found"}), 404

        if 'pb_client_package_id' in data:
            pb_client_package.pb_client_package_id = data['pb_client_package_id']
        if 'name' in data:
            pb_client_package.name = data['name']
        if 'payment_status' in data:
            pb_client_package.payment_status = data['payment_status']
        if 'confirmation_status' in data:
            pb_client_package.confirmation_status = data['confirmation_status']
        if 'hasSessionHistory' in data:
            pb_client_package.hasSessionHistory = data['hasSessionHistory']
        if 'is_subscription' in data:
            pb_client_package.is_subscription = data['is_subscription']
        if 'cancellable' in data:
            pb_client_package.cancellable = data['cancellable']
        if 'confirmed' in data:
            pb_client_package.confirmed = data['confirmed']
        if 'is_ongoing' in data:
            pb_client_package.is_ongoing = data['is_ongoing']
        if 'pb_client_meta_data' in data:
            pb_client_package.pb_client_meta_data = data['pb_client_meta_data']
        if 'user_id' in data:
            pb_client_package.user_id = data['user_id']
        if 'client_record_id' in data:
            pb_client_package.client_record_id = data['client_record_id']
        if 'pb_package_id' in data:
            pb_client_package.pb_package_id = data['pb_package_id']

        db.session.commit()
        return jsonify({"message": "PbClientPackage updated successfully", "pb_client_package": pb_client_package.to_dict()}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error updating PbClientPackage: {str(e)}")
        return jsonify({"error": "Database Error"}), 500

@pb_client_package_routes.route('/pb-client-packages/<uuid:pb_client_package_id>', methods=['DELETE'])
@api_key_required
@token_required
def delete_pb_client_package(current_user, pb_client_package_id):
    try:
        pb_client_package = PbClientPackage.query.get(pb_client_package_id)
        if not pb_client_package:
            return jsonify({"error": "PbClientPackage not found"}), 404

        db.session.delete(pb_client_package)
        db.session.commit()
        return jsonify({"message": "PbClientPackage deleted successfully"}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error deleting PbClientPackage: {str(e)}")
        return jsonify({"error": "Database Error"}), 500

@pb_client_package_routes.route('/pb-client-packages', methods=['GET'])
@api_key_required
@token_required
def get_pb_client_packages(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        search_text = request.args.get('search_text', '').strip()

        query = PbClientPackage.query

        if search_text:
            search_text = f"%{search_text}%"
            query = query.filter(
                or_(
                    PbClientPackage.pb_client_package_id.ilike(search_text),
                    PbClientPackage.name.ilike(search_text),
                    PbClientPackage.payment_status.ilike(search_text),
                    PbClientPackage.confirmation_status.ilike(search_text)
                )
            )

        pb_client_packages = query.paginate(page=page, per_page=per_page)
        pb_client_packages_json = [record.to_dict() for record in pb_client_packages.items]

        pagination_data = {
            "total_count": pb_client_packages.total,
            "page": page,
            "per_page": per_page,
            "total_pages": pb_client_packages.pages,
            "prev_page": url_for('pb_client_package_routes.get_pb_client_packages', page=pb_client_packages.prev_num, per_page=per_page) if pb_client_packages.has_prev else None,
            "next_page": url_for('pb_client_package_routes.get_pb_client_packages', page=pb_client_packages.next_num, per_page=per_page) if pb_client_packages.has_next else None,
        }

        response_data = {
            "pb_client_packages": pb_client_packages_json,
            "pagination": pagination_data
        }

        return jsonify(response_data), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error retrieving PbClientPackages: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving PbClientPackages: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500
