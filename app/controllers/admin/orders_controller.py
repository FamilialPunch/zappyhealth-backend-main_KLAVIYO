import logging
from flask import Blueprint, jsonify, request, url_for
from app.models import Order, ClientRecord
from app.helpers.email_and_sms_helper import send_email_to_support_for_duplicate_order_to_pharmacy
from app.schemas import OrderSchema
from app.database import db
from sqlalchemy import exc, or_, desc, asc, func
from datetime import datetime, timedelta
import bcrypt
from sqlalchemy import not_
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from pydantic import ValidationError

from app.helpers.login_helper import token_required, api_key_required
from app.helpers.users_helper import find_user
from app.helpers.ups_tracking_helper import extract_tracking_timeline
from app.helpers.error_handler_helper import pydantic_validattion_handler
from app.helpers.manual_order_helper import generate_manual_orders
from app.services.lifefile_service import placed_client_order_lifefile
from app.services.boothwyn_pharmacy_service import send_order_to_pharmacy_boothwyn, delete_order_from_pharmacy
from app.services.absolute_rx_pharmacy_service import create_order_on_absolute_rx, delete_order_from_absolute_rx
from app.workers import check_env
from app.services import delete_session_note
from app.helpers.medication_dose_helper import STATE_PHARMACY, PLAN_MAP, LONGEVITY_MEDICATIONS_WITH_STACKS
from app.workers import compose_and_send_order_csv

order_routes = Blueprint('order_routes', __name__)
logger = logging.getLogger(__name__)

@order_routes.route('/orders', methods=['GET'])
@api_key_required
@token_required
def get_orders(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        medication = request.args.get('medication', '').strip()
        tracking_number = request.args.get('tracking_number', '').strip()
        email = request.args.get('email', '').strip()
        start_order_date = request.args.get('start_order_date', '').strip()
        end_order_date = request.args.get('end_order_date', '').strip()
        ups_status = request.args.get('status', '').strip()
        order_delivered = request.args.get('order_delivered', '').strip()
        start_created_at = request.args.get('start_created_at', '').strip()
        end_created_at = request.args.get('end_created_at', '').strip()
        order_source = request.args.get('order_source', '').strip()
        order_note = request.args.get('order_note', '').strip()
        sort_by = request.args.get('sort_by', 'order_date').strip()
        sort_order = request.args.get('sort_order', 'desc').strip()
        download = request.args.get('download', '').strip()
        added_to_sheet = request.args.get('added_to_sheet', '').strip()
        pharmacy_order_id = request.args.get('pharmacy_order_id', '').strip()
        pharmacy = request.args.get('pharmacy', '').strip()
        is_deleted = request.args.get('is_deleted', '').strip()
        email_address = request.args.get('email_address', '').strip()

        if is_deleted == 'true':
            orders_query = Order.query.filter(Order.parent_order_id.is_(None), (Order.is_deleted.is_(True)))
        elif is_deleted == 'false':
            orders_query = Order.query.filter(Order.parent_order_id.is_(None))
        else:
            orders_query = Order.query.filter(Order.parent_order_id.is_(None), (Order.is_deleted.is_(False)) | (Order.is_deleted.is_(None)))

        if medication:
            orders_query =  orders_query.filter(Order.medication == medication)

        if order_note == 'true':
            orders_query =  orders_query.filter(Order.order_note_id.isnot(None))
        elif order_note == 'false':
            orders_query =  orders_query.filter(Order.order_note_id.is_(None))

        if tracking_number:
            orders_query = orders_query.filter(Order.tracking_number.ilike(f'%{tracking_number}%'))

        if order_source:
            orders_query = orders_query.filter_by(order_source=order_source)

        if start_order_date or end_order_date:
            try:
                start_order_date = datetime.strptime(start_order_date, '%m/%d/%Y') if start_order_date else None
                end_order_date = datetime.strptime(end_order_date, '%m/%d/%Y') if end_order_date else None

                if start_order_date and end_order_date and start_order_date > end_order_date:
                    return jsonify({"error": "start_order_date cannot be after end_order_date."}), 400

                if start_order_date and end_order_date:
                    start_order_date = start_order_date.replace(hour=0, minute=0, second=0, microsecond=0)
                    end_order_date = end_order_date.replace(hour=23, minute=59, second=59, microsecond=999999)
                    orders_query = orders_query.filter(Order.order_date.between(start_order_date, end_order_date))

            except ValueError:
                return jsonify({"error": "Invalid date format for session_date. Use MM/DD/YYYY."}), 400

        if start_created_at or end_created_at:
            try:
                start_created_at = datetime.strptime(start_created_at, '%m/%d/%Y') if start_created_at else None
                end_created_at = datetime.strptime(end_created_at, '%m/%d/%Y') if end_created_at else None

                if start_created_at and end_created_at and start_created_at > end_created_at:
                    return jsonify({"error": "start_created_at cannot be after end_created_at."}), 400

                if start_created_at and end_created_at:
                    start_created_at = start_created_at.replace(hour=0, minute=0, second=0, microsecond=0)
                    end_created_at = end_created_at.replace(hour=23, minute=59, second=59, microsecond=999999)
                    orders_query = orders_query.filter(Order.created_at.between(start_created_at, end_created_at))

            except ValueError:
                return jsonify({"error": "Invalid date format for created_at. Use MM/DD/YYYY."}), 400


        if email:
            client_record = ClientRecord.query.filter(ClientRecord.email.ilike(f'%{email}%')).first()
            if client_record:
                orders_query = orders_query.filter_by(client_record_id=client_record.id)
            else:
                return jsonify({"error": "No client record found with email!"}), 404

        if ups_status:
            orders_query = orders_query.filter(Order.ups_status == ups_status)

        if order_delivered == 'true' :
            orders_query = orders_query.filter(Order.ups_status=='Delivered')
        elif order_delivered == 'false':
            orders_query = orders_query.filter(Order.ups_status!='Delivered')

        if added_to_sheet:
            orders_query = orders_query.filter(Order.added_to_sheet == added_to_sheet)
        if pharmacy_order_id:
            if pharmacy_order_id == "true":
                orders_query = orders_query.filter(Order.pharmacy_order_id.isnot(None))
            else:
                orders_query = orders_query.filter(
                    Order.pharmacy_order_id.is_(None),
                    Order.send_to_pharmacy_button == True,
                    Order.pharmacy.in_(['Hallandale', 'Boothwyn', 'Vios', 'AbsoluteRx'])
                )

        if pharmacy:
            orders_query = orders_query.filter(Order.pharmacy == pharmacy)

        column = getattr(Order, sort_by)
        order_func = desc if sort_order == 'desc' else asc
        orders_query = orders_query.order_by(order_func(column))

        if download and email_address:
            order_ids = [order.id for order in orders_query.all()]
            compose_and_send_order_csv.apply_async(args=[order_ids, email_address, current_user.id, sort_by, sort_order])
            return jsonify({"message": "You will receive email shortly with attached csv file."}), 200

        orders_paginated = orders_query.paginate(page=page, per_page=per_page)
        orders_json = [order.to_dict() for order in orders_paginated.items]

        # Orders Analytics
        total_order_count = orders_query.count()
        order_with_tracking_number = orders_query.filter(
            Order.tracking_number != None,
            Order.tracking_number != '',
        ).count()
        order_count_in_transit = orders_query.filter(
            Order.ups_status.notin_(['Delivered', 'Pending', 'Canceled'])
        ).count()
        total_order_delivered_count = orders_query.filter_by(ups_status='Delivered').count()

        data = {
                'total_order_count': total_order_count,
                'order_with_tracking_number': order_with_tracking_number,
                'order_count_in_transit': order_count_in_transit,
                'total_order_delivered_count': total_order_delivered_count
            }

        pagination_data = {
            "total_count": orders_paginated.total,
            "page": page,
            "per_page": per_page,
            "total_pages": orders_paginated.pages,
            "prev_page": url_for('order_routes.get_orders', page=orders_paginated.prev_num, per_page=per_page, _external=True) if orders_paginated.has_prev else None,
            "next_page": url_for('order_routes.get_orders', page=orders_paginated.next_num, per_page=per_page, _external=True) if orders_paginated.has_next else None,
        }
        response_data = {
            "pagination": pagination_data,
            "orders": orders_json,
            "orders_analytics": data
        }
        return jsonify(response_data), 200
    except exc.SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": "Database Error", "details": str(e)}), 500
    except Exception as e:
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500

@order_routes.route('/orders/ups-dropdown', methods=['GET'])
@api_key_required
@token_required
def ups_status_dropdown(current_user):
    try:
        unique_statuses = Order.query.with_entities(Order.ups_status).distinct().all()
        statuses_list = [status[0] for status in unique_statuses if status[0] not in (None, '')]
        return jsonify({"ups_status": statuses_list}), 200
    except Exception as e:
        return jsonify({"message": str(e)}), 500

@order_routes.route('/orders/create-manual-order', methods=['POST'])
@api_key_required
@token_required
def create_manual_order(current_user):
    try:
        data = request.get_json()
        print(data)

        medication = data.get('medication')
        initial_dose = data.get('initial_dose')
        plan_name = data.get('plan_name')
        goals = data.get('goals', None)
        plan_count = PLAN_MAP.get(plan_name)

        client_record = ClientRecord.query.get(data.get('client_record_id'))
        if not client_record:
            return jsonify({"error": "Client record not found"}), 404

        profile = client_record.profile
        state_code = profile.get("address", {}).get("region", "")

        available_pharmacy = None
        for pharmacy, states in STATE_PHARMACY.items():
            if state_code in states:
                available_pharmacy = pharmacy
                break

        if not available_pharmacy:
            return jsonify({"error": f"No pharmacy services available for the state {state_code}"}), 400
        if medication.lower() == "liraglutide" and not goals:
            return jsonify({"error": "For Liraglutide goals must be present"}), 400
        if medication in LONGEVITY_MEDICATIONS_WITH_STACKS and plan_name != 'Month to month':
            return jsonify({"error": "Plan must be month to month for longevity orders."}), 400
        if plan_count > 3 and medication == 'Tirzepatide':
            return jsonify({"error": "Plan greater than 3 month duration is not available for tirzepatide."}), 400
        if plan_count > 3 and available_pharmacy == "Boothwyn":
            return jsonify({"error": "This plan is not available for Boothwyn pharmacy."}), 400

        order, order_dict = generate_manual_orders(medication, initial_dose, plan_name, client_record, goals)
        if order:
            order.created_by_user_id = current_user.id
            for child_order in order.child_orders:
                child_order.created_by_user_id = current_user.id
            db.session.commit()
            return jsonify({
                "message": "Order created successfully",
                "order": order.to_dict(),
                "pharmacy": available_pharmacy
            }), 200
        else:
            return jsonify({"error": "There was an issue processing the order"}), 500
    except IntegrityError as e:
        db.session.rollback()  # Rollback any changes if the error occurs
        return jsonify({"error": "Cannot create order --> " + str(e.orig)}), 400  # Return the error message from the exception
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback any changes in case of an error
        return jsonify({"error": "Database error occurred", "details": str(e)}), 500
    except KeyError as e:
        return jsonify({"error": f"Missing required field: {str(e)}"}), 400
    except Exception as e:
        return jsonify({"error": "An unexpected error occurred", "details": str(e)}), 500

@order_routes.route('/orders/order-timeline/<uuid:order_id>', methods=['GET'])
@api_key_required
@token_required
def ups_timeline(current_user, order_id):
    try:
        order = Order.query.get_or_404(order_id)
        if order.tracking_number:
            data = extract_tracking_timeline(order.tracking_number)
            return jsonify({"timeline": data}), 200
        else:
            return jsonify({"error": "Tracking Number not found"}), 404
    except Exception as e:
        return jsonify({"message": str(e)}), 500

@order_routes.route('/client-orders', methods=['GET'])
@api_key_required
@token_required
def get_client_orders(current_user):
    try:
        client_id = request.args.get('client_id')
        if not (client_id):
            return jsonify({"error": "Client ID is missing"}), 404

        client = ClientRecord.query.get(client_id)
        if not client:
            return jsonify({"error": "Client Record not found"}), 404

        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        orders_query = Order.query.filter((Order.is_deleted.is_(False)) | (Order.is_deleted.is_(None)))
        orders_query = orders_query.filter_by(client_record_id=client.id).order_by(Order.order_date.desc())

        twenty_days_ago = datetime.utcnow() - timedelta(days=20)
        recent_order = Order.query.filter(
                Order.is_deleted == False,
                Order.client_record_id == client_id,
                Order.order_date >= twenty_days_ago
            ).order_by(Order.order_date.desc()).first()

        orders_paginated = orders_query.paginate(page=page, per_page=per_page)
        orders_json = [order.to_dict() for order in orders_paginated.items]
        pagination_data = {
            "total_count": orders_paginated.total,
            "page": page,
            "per_page": per_page,
            "total_pages": orders_paginated.pages,
            "prev_page": url_for('order_routes.get_client_orders', page=orders_paginated.prev_num, per_page=per_page, _external=True) if orders_paginated.has_prev else None,
            "next_page": url_for('order_routes.get_client_orders', page=orders_paginated.next_num, per_page=per_page, _external=True) if orders_paginated.has_next else None,
        }
        response_data = {
            "pagination": pagination_data,
            "client": client.to_dict(),  # Convert client record to JSON
            "orders": orders_json,
            "has_recent_order":True if recent_order else False
        }
        return jsonify(response_data), 200
    except exc.SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": "Database Error", "details": str(e)}), 500
    except Exception as e:
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500

@order_routes.route('/orders', methods=['POST'])
@api_key_required
@token_required
def create_order(current_user):
    data = request.get_json()
    client_id = request.args.get('client_id')

    if not data:
        return jsonify({"error": "Body payload is missing"}), 404

    if not (client_id):
        return jsonify({"error": "Client ID is missing"}), 404

    client = ClientRecord.query.get(client_id)

    if not client:
        return jsonify({"error": "Client Record not found"}), 404

    try:
        order_data = OrderSchema(**data, client_record_id=client.id)  # This will validate and parse the data

        order = Order(
            client_record_id=client.id,
            order_date=order_data.order_date,
            vial_size=order_data.vial_size,
            initial_dose=order_data.initial_dose,
            units=order_data.units,
            tracking_number=order_data.tracking_number,
            medication=order_data.medication,
            status=order_data.status,
            pharmacy=order_data.pharmacy,
            shipping_carrier=order_data.shipping_carrier
        )

        db.session.add(order)
        db.session.commit()
        return jsonify({"message": "Order created successfully", "order_id": order.id}), 201

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

    except ValidationError as ve:
        return pydantic_validattion_handler(ve)

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {str(e)}"}), 500

@order_routes.route('/orders/<uuid:order_id>', methods=['DELETE'])
@api_key_required
@token_required
def delete_order(current_user, order_id):
    try:
        order = Order.query.get(order_id)
        if not order:
            return jsonify({"error": "Order entry not found"}), 404

        if order.pharmacy_order_id and order.pharmacy == "Boothwyn":
            response, message = delete_order_from_pharmacy(str(order.id))
            if not response:
                return jsonify({"error": message}), 400
        elif order.pharmacy_order_id and order.pharmacy == "AbsoluteRx":
            response, message = delete_order_from_absolute_rx(str(order.pharmacy_order_id))
            if not response:
                return jsonify({"error": message}), 400

        status = None
        if order.order_note_id:
            status = delete_session_note(order.order_note_id)

        soft_delete_order(order, current_user)
        if status:
            message = "Order and PB Order-Note Deleted Successfully."
        else:
            message = "Order deleted successfully"
        return jsonify({
            "message": message,
            "deleted_from_pharmacy": bool(order.pharmacy_order_id)
        }), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

def soft_delete_order(order, current_user):
    for child_order in order.child_orders:
        print(f"Soft deleting Child Order --> {child_order.id}")
        child_order.is_deleted = True
        child_order.deleted_at = datetime.utcnow()

    order.is_deleted = True
    order.order_deleted_by_user_id = current_user.id
    order.deleted_at = datetime.utcnow()
    db.session.commit()

@order_routes.route('/orders/<uuid:order_id>', methods=['PUT'])
@api_key_required
@token_required
def update_order(current_user, order_id):
    data = request.get_json()
    try:
        order = Order.query.get_or_404(order_id)
        if order:
            if 'order_date' in data:
                order.order_date = datetime.strptime(data.get('order_date'), '%m/%d/%Y')
            if 'vial_size' in data:
                order.vial_size = data.get('vial_size')
            if 'initial_dose' in data:
                order.initial_dose = data.get('initial_dose')
            if 'units' in data:
                order.units = data.get('units')
            if 'tracking_number' in data:
                order.tracking_number = data.get('tracking_number')
            if 'status' in data:
                order.status = data.get('status')
            if 'ups_status' in data:
                order.ups_status = data.get('ups_status')
            if 'pharmacy' in data:
                order.pharmacy = data.get('pharmacy')
            if 'shipping_carrier' in data:
                order.shipping_carrier = data.get('shipping_carrier')
            if 'medication' in data:
                order.medication = data.get('medication')
            db.session.commit()
        return jsonify({"message": "Order Update successfully", "order": order.to_dict()}), 201
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@order_routes.route('/orders/send-to-pharmacy/<uuid:order_id>', methods=['POST'])
@api_key_required
@token_required
def send_order_to_pharmacy(current_user, order_id):
    try:
        order = Order.query.get(order_id)
        if not order:
            return jsonify({"warning": "Order entry not found"}), 404

        if order.parent_order_id:
            return jsonify({"warning": "Can't send child order to pharmacy"}), 404

        consent = request.json.get("consent", False)
        order_confirmation = request.json.get("order_confirmation", False)
        pharmacy = order.pharmacy
        client_record = order.client_record
        existing_order = Order.query.filter(
            Order.client_record_id == order.client_record_id,
            Order.created_at >= datetime.utcnow() - timedelta(days=10),
            Order.id != order.id,
            Order.parent_order_id == None,
            or_(Order.is_deleted == False, Order.is_deleted == None),
        ).first()

        profile = client_record.profile if client_record.profile else {}
        state = profile.get("address", {}).get("region") if "address" in profile else ""

        if order.medication.lower() in ['nad+ nasal spray', 'nad+', 'glutathione', 'sermorelin'] and state in STATE_PHARMACY.get("Boothwyn"):
            return jsonify({"warning": f"Currently system is not able to ship {order.medication} to {state} address."}), 404


        if pharmacy == "AbsoluteRx":
            result, message = create_order_on_absolute_rx(order.id, order_confirmation=order_confirmation)
        elif pharmacy == "Boothwyn":
            result, message = send_order_to_pharmacy_boothwyn(order.id, order_confirmation=order_confirmation)
        else:
            result, message = placed_client_order_lifefile(order.id, order_confirmation=order_confirmation)

        if not order_confirmation:
            response = {
                "message": "Please confirm the order",
                "order_details": result["order_details"],
                "address": result["address"]
            }
            if existing_order:
                response["consent"] = "required"
                response["warning"] = f"An order has already been placed within the last 10 days for {client_record.first_name} {client_record.last_name}. Please provide consent to create a new order."
            return jsonify(response), 200

        if order_confirmation:
            if existing_order and not consent:

                if pharmacy == "AbsoluteRx":
                    preview_result, message = create_order_on_absolute_rx(order.id, order_confirmation=False)
                elif pharmacy == "Boothwyn":
                    preview_result, message = send_order_to_pharmacy_boothwyn(order.id, order_confirmation=False)
                else:
                    preview_result, message = placed_client_order_lifefile(order.id, order_confirmation=False)

                return jsonify({
                    "consent": "required",
                    "warning": "Consent is required for duplicate orders",
                    "order_details": preview_result["order_details"],
                    "address": preview_result["address"]
                }), 400

            if result:
                order.sended_to_pharmacy_by_user_id = current_user.id
                order.sended_to_pharmacy_at = datetime.utcnow()
                db.session.commit()
                if existing_order:
                    send_email_to_support_for_duplicate_order_to_pharmacy(order)
                return jsonify({"message": message}), 200
            else:
                return jsonify({"warning": message}), 409

    except ValueError as ve:
        return jsonify({"error": str(ve)}), 400
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": f"Database error: {str(e)}"}), 500
    except Exception as e:
        return jsonify({"error": f"Unexpected error: {str(e)}"}), 500
