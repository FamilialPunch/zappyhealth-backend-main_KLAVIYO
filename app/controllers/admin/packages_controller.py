import logging
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import or_, desc, asc
from app.database import db
from app.models import Package, PbPackage
from app.helpers.login_helper import token_required, api_key_required

package_routes = Blueprint('package_routes', __name__)
logger = logging.getLogger(__name__)

# GET Package by ID
@package_routes.route('/packages/<uuid:package_id>', methods=['GET'])
@api_key_required
@token_required
def get_package(current_user, package_id):
    try:
        package = Package.query.get(package_id)
        if not package:
            return jsonify({"error": "Package entry not found"}), 404
        return package.to_dict(), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

## PB Packages names
@package_routes.route('/packages/pb_packages', methods=['GET'])
@api_key_required
@token_required
def get_pb_packages(current_user):
    try:
        packages = PbPackage.query.all()
        return [package.to_dict() for package in packages], 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

# CREATE a new Package
@package_routes.route('/packages', methods=['POST'])
@api_key_required
@token_required
def create_package(current_user):
    data = request.get_json()
    try:
        package = Package(
            pb_package_id=data.get('pb_package_id'),
            medication=data.get('medication'),
            discount=data.get('discount'),
            plan=data.get('plan'),
            invoice_amount=data.get('invoice_amount'),
            payment_plan_start_after=data.get('payment_plan_start_after'),
            payment_plan_duration=data.get('payment_plan_duration'),
            payment_plan_amount=data.get('payment_plan_amount'),
            payment_plan_2_duration=data.get('payment_plan_2_duration'),
            payment_plan_2_amount=data.get('payment_plan_2_amount'),
            pharmacy_id=data.get('pharmacy_id'),
            service_type=data.get('service_type')
        )
        db.session.add(package)
        db.session.commit()
        return jsonify({"message": "Package entry created successfully", "package": package.to_dict()}), 201
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

# UPDATE an existing Package by ID
@package_routes.route('/packages/<uuid:package_id>', methods=['PUT'])
@api_key_required
@token_required
def update_package(current_user, package_id):
    data = request.get_json()
    try:
        package = Package.query.get(package_id)
        if not package:
            return jsonify({"error": "Package entry not found"}), 404
        # Update only fields provided in the request
        if 'pb_package_id' in data:
            package.pb_package_id = data.get('pb_package_id')
        if 'medication' in data:
            package.medication = data.get('medication')
        if 'discount' in data:
            package.discount = data.get('discount')
        if 'plan' in data:
            package.plan = data.get('plan')
        if 'insurance' in data:
            package.insurance = data.get('insurance')
        if 'invoice_amount' in data:
            package.invoice_amount = data.get('invoice_amount')
        if 'payment_plan_start_after' in data:
            package.payment_plan_start_after = data.get('payment_plan_start_after')
        if 'payment_plan_duration' in data:
            package.payment_plan_duration = data.get('payment_plan_duration')
        if 'payment_plan_amount' in data:
            package.payment_plan_amount = data.get('payment_plan_amount')
        if 'payment_plan_2_duration' in data:
            package.payment_plan_2_duration = data.get('payment_plan_2_duration')
        if 'payment_plan_2_amount' in data:
            package.payment_plan_2_amount = data.get('payment_plan_2_amount')
        if 'invoice_amount_redrock' in data:
            package.invoice_amount_redrock = data.get('invoice_amount_redrock')
        if 'payment_plan_amount_redrock' in data:
            package.payment_plan_amount_redrock = data.get('payment_plan_amount_redrock')
        if 'invoice_amount_vios' in data:
            package.invoice_amount_vios = data.get('invoice_amount_vios')
        if 'payment_plan_amount_vios' in data:
            package.payment_plan_amount_vios = data.get('payment_plan_amount_vios')
        if 'invoice_amount_starter' in data:
            package.invoice_amount_starter = data.get('invoice_amount_starter')
        if 'invoice_amount_starter_redrock' in data:
            package.invoice_amount_starter_redrock = data.get('invoice_amount_starter_redrock')
        if 'invoice_amount_starter_vios' in data:
            package.invoice_amount_starter_vios = data.get('invoice_amount_starter_vios')
        if 'invoice_amount_boothwyn' in data:
            package.invoice_amount_boothwyn = data.get('invoice_amount_boothwyn')
        if 'invoice_amount_starter_boothwyn' in data:
            package.invoice_amount_starter_boothwyn = data.get('invoice_amount_starter_boothwyn')
        if 'is_active' in data:
            package.is_active = data.get('is_active')
        if 'pharmacy_id' in data:
            package.pharmacy_id = data.get('pharmacy_id')
        if 'service_type' in data:
            package.service_type = data.get('service_type')

        db.session.commit()
        return jsonify({"message": "Package entry updated successfully", "package": package.to_dict()}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

# DELETE Package by ID
@package_routes.route('/packages/<uuid:package_id>', methods=['DELETE'])
@api_key_required
@token_required
def delete_package(current_user, package_id):
    try:
        package = Package.query.get(package_id)
        if not package:
            return jsonify({"error": "Package entry not found"}), 404

        db.session.delete(package)
        db.session.commit()
        return jsonify({"message": "Package entry deleted successfully"}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

# GET multiple Packages with Pagination and Search
@package_routes.route('/packages', methods=['GET'])
@api_key_required
@token_required
def get_packages(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        medication = request.args.get('medication', '').strip()
        plan = request.args.get('plan', '').strip()
        insurance = request.args.get('insurance', '').strip()
        is_active = request.args.get('status')
        sort_by = request.args.get('sort_by', 'created_at').strip()
        sort_order = request.args.get('sort_order', 'desc').strip()
        name = request.args.get('name', '').strip()

        query = Package.query.join(PbPackage)

        if is_active == "True":
            query = query.filter(Package.is_active == True)
        elif is_active == "False":
            query = query.filter(Package.is_active == False)

        if insurance == "True":
            query = query.filter(Package.insurance == True)
        elif insurance == "False":
            query = query.filter(Package.insurance == False)

        if plan:
            query = query.filter(Package.plan.ilike(f"%{plan}%"))

        if medication:
            query = query.filter(Package.medication.ilike(f"%{medication}%"))

        if name:
            query = query.filter(PbPackage.name.ilike(f"%{name}%"))

        column = getattr(Package, sort_by)
        order_func = desc if sort_order == 'desc' else asc
        packages = query.order_by(order_func(column)).paginate(page=page, per_page=per_page)
        packages_json = [record.to_dict() for record in packages.items]
        pagination_data = {
            "total_count": packages.total,
            "page": page,
            "per_page": per_page,
            "total_pages": packages.pages,
            "prev_page": url_for('package_routes.get_packages', page=packages.prev_num, per_page=per_page) if packages.has_prev else None,
            "next_page": url_for('package_routes.get_packages', page=packages.next_num, per_page=per_page) if packages.has_next else None,
        }

        response_data = {
            "packages": packages_json,
            "pagination": pagination_data
        }

        return jsonify(response_data), 200
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error retrieving packages: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving packages: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500
