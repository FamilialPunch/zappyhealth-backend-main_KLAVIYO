import logging
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy import exc, or_, desc, asc, cast, Date
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError
from app.models import FormRequest, ClientRecord, PbPackage, Discount, Package, User, PbInvoice
from app.services import task_email_trigger_ic, create_session_note, create_invoice, sync_form_requests, get_invoice_status, delete_client_invoice, update_session_note, update_ygt_insurance_sheet
from app.database import db
from app.helpers.login_helper import api_key_required, token_required
from app.helpers.ai_summariser_ic import process_prompt_refresh_endpoint
from app.helpers.order_helper import generate_orders
from app.helpers.manual_order_helper import PLAN_MAP
from sqlalchemy import or_, func
from app.workers.jobs.practice_better_job import save_form_requests_to_db

form_request_routes = Blueprint('form_request_routes', __name__)
logger = logging.getLogger(__name__)

@form_request_routes.route('/form-requests', methods=['GET'])
@api_key_required
@token_required
def get_form_requests(current_user):
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    client_record_id = request.args.get('client_record_id')
    completed_at_gte = request.args.get('completed_at_gte', '').strip()
    completed_at_lte = request.args.get('completed_at_lte', '').strip()
    status = request.args.get('status', '').strip()
    first_name = request.args.get('first_name', '').strip()
    completed = request.args.get('completed', '').strip()
    last_name = request.args.get('last_name', '').strip()
    consultant_id = request.args.get('consultant_id')
    email = request.args.get('email', '').strip()
    form_type = request.args.get('form_type', '').strip()
    preferred_medications = request.args.get('preferred_medications', '').strip()
    invoice_status = request.args.get('invoice_status', '').strip()


    sort_by = request.args.get('sort_by', 'created_at').strip()
    sort_order = request.args.get('sort_order', 'desc').strip()
    form_request_query = FormRequest.query


    if preferred_medications:
        form_request_query = form_request_query.filter(FormRequest.preferred_medications.ilike(f'%{preferred_medications}%'))

    if first_name:
        ids = ClientRecord.query.filter(
            ClientRecord.first_name.ilike(f'%{first_name}%')
        ).all()
        id_list = [record.id for record in ids]
        form_request_query = form_request_query.filter(FormRequest.client_record_id.in_(id_list))

    if last_name:
        ids = ClientRecord.query.filter(
            ClientRecord.last_name.ilike(f'%{last_name}%')
        ).all()
        id_list = [record.id for record in ids]
        form_request_query = form_request_query.filter(FormRequest.client_record_id.in_(id_list))

    if email:
        ids = ClientRecord.query.filter(ClientRecord.email.ilike(f'%{email}%')).all()
        id_list = [record.id for record in ids]
        form_request_query = form_request_query.filter(FormRequest.client_record_id.in_(id_list))

    if status:
        form_request_query = form_request_query.filter_by(status=status)

    if completed == 'true':
        form_request_query = form_request_query.filter_by(completed=True)
    elif completed == 'false':
        form_request_query = form_request_query.filter_by(completed=False)

    if form_type and form_type == "insurance":
        form_request_query = form_request_query.filter(
            FormRequest.form_id=="6463f6478b54b82d2bff1bae"
        )
    elif form_type and form_type == "self-pay":
        form_request_query = form_request_query.filter(
            FormRequest.form_id != "6463f6478b54b82d2bff1bae"
        )

    if client_record_id:
        form_request_query = form_request_query.filter_by(client_record_id=client_record_id)

    if completed_at_gte and completed_at_lte:
        try:
            completed_at_gte = datetime.strptime(completed_at_gte, '%m/%d/%Y').date()
            completed_at_lte = datetime.strptime(completed_at_lte, '%m/%d/%Y').date()

            form_request_query = form_request_query.filter(cast(FormRequest.completed_at, Date).between(completed_at_gte, completed_at_lte))

        except ValueError:
            return jsonify({"error": "Invalid date format. Use MM/DD/YYYY."}), 400

    if consultant_id:
        user = User.query.filter_by(pb_consultant_id=consultant_id).first()
        form_request_query = form_request_query.filter_by(user_id=user.id)

    if invoice_status:
        form_request_query = form_request_query.join(PbInvoice).filter(func.lower(PbInvoice.status) == invoice_status.lower())


    column = getattr(FormRequest, sort_by)
    order_func = desc if sort_order == 'desc' else asc
    form_request_query = form_request_query.order_by(order_func(column))

    try:
        form_request_paginated = form_request_query.paginate(page=page, per_page=per_page)
        form_request_json = [form_request.to_dict() for form_request in form_request_paginated.items]

        pagination_data = {
            "total_count": form_request_paginated.total,
            "page": page,
            "per_page": per_page,
            "total_pages": form_request_paginated.pages,
            "prev_page": url_for('form_request_routes.get_form_requests', page=form_request_paginated.prev_num, per_page=per_page, _external=True) if form_request_paginated.has_prev else None,
            "next_page": url_for('form_request_routes.get_form_requests', page=form_request_paginated.next_num, per_page=per_page, _external=True) if form_request_paginated.has_next else None,
        }
        response_data = {
            "pagination": pagination_data,
            "form_requests": form_request_json
        }
        return jsonify(response_data), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": "Database Error", "details": str(e)}), 500
    except Exception as e:
        return jsonify({"error": "Internal Server Error", "details": str(e)}), 500


@form_request_routes.route('/form-requests/<uuid:form_request_id>', methods=['GET'])
@api_key_required
@token_required
def get_form_request(current_user, form_request_id):
    try:
        form_request = FormRequest.query.get(form_request_id)
        form_count = FormRequest.query.filter_by(client_record_id=form_request.client_record_id).count()
        if form_request:
            return jsonify({"form_request": form_request.to_dict() | {"form_count": form_count}}), 200
        else:
            return jsonify({"error": "No form request record found"}), 404
    except Exception as e:
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500


@form_request_routes.route('/form-requests/send-task-email/<uuid:form_request_id>', methods=['PUT'])
@api_key_required
@token_required
def send_task_email(current_user, form_request_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body payload is missing"}), 400

    try:
        form_request = FormRequest.query.get(form_request_id)
        if form_request:
            if 'task_message' in data:
                form_request.task_message = data.get('task_message')
                db.session.commit()
                task_email_trigger_ic(form_request.client_record, form_request)
            return jsonify({"message": "Task email queued successfully", "task_message": data.get('task_message'), "form_request": form_request.to_dict()}), 200
        else:
            return jsonify({"error": "No form request record found"}), 404

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

@form_request_routes.route('/form-requests/make-session-note/<uuid:form_request_id>', methods=['PUT'])
@api_key_required
@token_required
def make_session_note(current_user, form_request_id):
    from app.models.form_request import calculate_ic_package_amount
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body payload is missing"}), 400

    try:
        form_request = FormRequest.query.get(form_request_id)
        form_count = FormRequest.query.filter_by(client_record_id=form_request.client_record_id).count()
        invoice_amount, email_amount = calculate_ic_package_amount(form_request)
        status = data.get('status', None)
        if form_request:
            if form_request.form_id == "67d4844488106d5b16fdb991":
                note_template_id = "680231dc784467b4924a4fd8"
            else:
                note_template_id = "670785928f331cd39c5628fb"

            if form_request.medication == "No Order":
                api_status, note_id = create_session_note(note_template_id, form_request.client_record_id, form_request, None, None, '')
                if api_status and note_id:
                    form_request.status = status
                    form_request.reviewed_by_user_id = current_user.id
                    form_request.session_note_id = note_id
                    form_request.has_session_note = True
                    db.session.commit()
                    return jsonify({"message": "No Order will send to client.", "form_request": form_request.to_dict() | {"form_count": form_count}}), 200

            if invoice_amount <= 0:
                return jsonify({"error": "Invalid invoice amount. Please verify amount in Package tab and try again."}), 400

            if form_request.discount_dict:
                discount_data = form_request.discount_dict
                email_amount = email_amount - discount_data.get('amount')
                if email_amount <= 0:
                    return jsonify({"error": "Invalid invoice amount, The final amount is zero or negative after discount."}), 400

            if status in ['Reviewed', 'Follow-up']:
                if form_request.status == "Reviewed":
                    return jsonify({"warning": "Form is locked. No futher actions can performed.", "form_request": form_request.to_dict()| {"form_count": form_count}}), 409

                api_status, note_id = None, None
                if not form_request.session_note_id:
                    api_status, note_id = create_session_note(note_template_id, form_request.client_record_id, form_request, None, None, '')
                    if api_status and note_id:
                        form_request.session_note_id = note_id
                        form_request.reviewed_by_user_id = current_user.id
                        form_request.has_session_note = True
                        db.session.commit()
                else:
                    api_status, note_id = True, True

                if form_request.form_id == "6463f6478b54b82d2bff1bae":
                    data_dict = {'Zepbound Dose': form_request.zepbound_dose, 'Wegovy Dose': form_request.wegovy_dose }
                    sheet_status = update_ygt_insurance_sheet(form_request.form_request_id, data_dict)
                    if api_status and sheet_status:
                        form_request.status = status
                        form_request.reviewed_by_user_id = current_user.id
                        db.session.commit()
                        return jsonify({"message": "Session Note and Insurance YGT Sheet Updated Successfully,", "form_request": form_request.to_dict() | {"form_count": form_count}}), 200
                    else:
                       return jsonify({"warning": "Must be Something wrong with PB and Form is not updated on YGT Sheet. Try again in few minutes."}), 409
                else:
                    invoice_status = None
                    if api_status and note_id:
                        if (not form_request.pb_invoice):
                            invoice_status, message = create_invoice(form_request)
                        else:
                            invoice_status = True

                    if api_status and invoice_status:
                        form_request.status = status
                        form_request.reviewed_by_user_id = current_user.id
                        db.session.commit()
                        return jsonify({"message": "Session Note and Invoice Created Successfully", "form_request": form_request.to_dict() | {"form_count": form_count}}), 200
                    else:
                        return jsonify({"warning": "Must be Something wrong with PB. Try again in few minutes."}), 409
            else:
               return jsonify({"error": "Status must be any one from 'Reviewed' or 'Follow-up'"}), 404
        else:
            return jsonify({"error": "No form request record found"}), 404

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

@form_request_routes.route('/form-requests/create-invoice/<uuid:form_request_id>', methods=['PUT'])
@api_key_required
@token_required
def create_invoice_form(current_user, form_request_id):
    try:
        form_request = FormRequest.query.get(form_request_id)
        form_count = FormRequest.query.filter_by(client_record_id=form_request.client_record_id).count()
        if form_request and form_request.status == "Reviewed":
            status, message = create_invoice(form_request)
            db.session.refresh(form_request)
            if status:
                return jsonify({"message": message, "form_request": form_request.to_dict() | {"form_count": form_count}}), 200
            else:
                return jsonify({"error": message, "form_request": form_request.to_dict() | {"form_count": form_count}}), 400
        else:
            return jsonify({"error": "No form request record found"}), 404
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

@form_request_routes.route('/form-requests/update-session-notes/<uuid:form_request_id>', methods=['PUT'])
@api_key_required
@token_required
def update_pb_session_notes(current_user, form_request_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body payload is missing"}), 400

    try:
        form_request = FormRequest.query.get(form_request_id)
        if not form_request:
            return jsonify({"error": "No form request record found"}), 404

        if form_request.form_id == "67d4844488106d5b16fdb991":
            note_template_id = "680231dc784467b4924a4fd8"
        else:
            note_template_id = "670785928f331cd39c5628fb"

        form_count = FormRequest.query.filter_by(client_record_id=form_request.client_record_id).count()
        update_fields = ['pt_notes', 'message_to_patient', 'ic_hpi', 'ic_pmh', 'ic_assessment_and_plan']
        for field in update_fields:
            if field in data:
                setattr(form_request, field, data[field])
                db.session.commit()

        if form_request.status != "Reviewed":
            return jsonify({"error": "Status must be 'Reviewed'"}), 404

        api_status, note_id = update_session_note(note_template_id, form_request.client_record_id, form_request, None, None)
        if not api_status or not note_id:
            return jsonify({"warning": "Something went wrong with PB, please try again in a few seconds", "form_request": form_request.to_dict()}), 409

        if form_request.pb_invoice:
            invoice_status, invoice_date = get_invoice_status(form_request.pb_invoice.pb_invoice_id)
            if invoice_status:
                return jsonify({"message": "Session Note updated successfully, Invoice is already paid", "form_request": form_request.to_dict() | {"form_count": form_count}}), 200
            else:
                if delete_client_invoice(form_request.pb_invoice.pb_invoice_id):
                    if 'medication' in data:
                        form_request.medication = data['medication']
                    if 'dose' in data:
                        form_request.dose = data['dose']
                    if 'goals' in data:
                        form_request.goals = data['goals']
                    if 'preferred_plan' in data:
                        form_request.preferred_plan = data['preferred_plan']
                    if 'starter_pack' in data:
                        form_request.starter_pack = data['starter_pack']
                    if 'discount' in data:
                        discount = data.get('discount')
                        if discount == '':
                            form_request.discount = None
                            form_request.discount_dict = None
                        else:
                            discount_obj = Discount.query.get(discount)
                            form_request.discount = discount
                            form_request.discount_dict = discount_obj.to_dict()
                    db.session.commit()
                    status, message = create_invoice(form_request)
                    if status:
                        return jsonify({"message": "Session Note updated and new invoice created successfully", "form_request": form_request.to_dict()}), 200
                    else:
                        return jsonify({"error": message, "form_request": form_request.to_dict() | {"form_count": form_count}}), 400
                else:
                    return jsonify({"warning": "Something went wrong with PB while creating invoices, please try again in a few seconds", "form_request": form_request.to_dict()}), 200
        else:
            if 'medication' in data:
                form_request.medication = data['medication']
            if 'dose' in data:
                form_request.dose = data['dose']
            if 'goals' in data:
                form_request.goals = data['goals']
            if 'preferred_plan' in data:
                form_request.preferred_plan = data['preferred_plan']
            if 'starter_pack' in data:
                form_request.starter_pack = data['starter_pack']
            if 'discount' in data:
                discount = data.get('discount')
                if discount == '':
                    form_request.discount = None
                    form_request.discount_dict = None
                else:
                    discount_obj = Discount.query.get(discount)
                    form_request.discount = discount
                    form_request.discount_dict = discount_obj.to_dict()
            db.session.commit()
            status = create_invoice(form_request)
            if status:
                return jsonify({"message": "Session Note updated and new invoice created successfully", "form_request": form_request.to_dict() | {"form_count": form_count}}), 200
            else:
                return jsonify({"error": "Something went wrong with invoice creation.", "form_request": form_request.to_dict() | {"form_count": form_count}}), 409

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

@form_request_routes.route('/form-requests/status-update', methods=['PUT'])
@api_key_required
@token_required
def status_update(current_user):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body payload is missing"}), 400

    try:
        form_ids = data.get('ids')
        if not isinstance(form_ids, list):
            return jsonify({"error": "Invalid 'ids' format. It should be a list."}), 400

        if not form_ids:
            return jsonify({"error": "No form IDs provided."}), 400

        updated_count = FormRequest.query.filter(FormRequest.id.in_(form_ids)).update({"status": "Archive"}, synchronize_session=False)
        db.session.commit()
        return jsonify({"message": f"Marked {updated_count} forms as archived successfully."})

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500


@form_request_routes.route('/form-requests/drop-downs/<uuid:form_request_id>', methods=['GET'])
@api_key_required
@token_required
def drop_downs(current_user, form_request_id):
    form_request = FormRequest.query.get(form_request_id)
    packages = list({package.plan for package in Package.query.all()})
    client_record = form_request.client_record

    discount = [
        {'name': f"{discount.code} - {discount.amount}", 'id': str(discount.id), 'selected': (str(discount.id) == form_request.discount)}
        for discount in Discount.query.all()
    ]
    preffered_plan = []
    for package in packages:
        preffered_plan.append({
            'name': package,
            'selected': (package == form_request.preferred_plan)  # Check against the selected package ID
        })

    return jsonify({"discount": discount, 'preffered_plan': preffered_plan}), 200

@form_request_routes.route('/form-requests/<uuid:form_request_id>', methods=['PUT'])
@api_key_required
@token_required
def update_form_request(current_user, form_request_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body payload is missing"}), 400

    try:
        form_request = FormRequest.query.get(form_request_id)

        if form_request:
            form_count = FormRequest.query.filter_by(client_record_id=form_request.client_record_id).count()
            if 'trustpilot_status' in data:
                form_request.trustpilot_status = data.get('trustpilot_status')
            if 'submit' in data:
                form_request.submit = data.get('submit')
            if 'medication' in data:
                form_request.medication = data.get('medication')
            if 'goals' in data:
                form_request.goals = data.get('goals')
            if 'dose' in data:
                form_request.dose = data.get('dose')
            if 'zepbound_dose' in data:
                form_request.zepbound_dose = data.get('zepbound_dose')
            if 'wegovy_dose' in data:
                form_request.wegovy_dose = data.get('wegovy_dose')
            if 'insurance' in data:
                form_request.insurance = data.get('insurance')
            if 'pt_notes' in data:
                form_request.pt_notes = data.get('pt_notes')
            if 'message_to_patient' in data:
                form_request.message_to_patient = data.get('message_to_patient')
            if 'ic_hpi' in data:
                form_request.ic_hpi = data.get('ic_hpi')
            if 'ic_pmh' in data:
                form_request.ic_pmh = data.get('ic_pmh')
            if 'ic_assessment_and_plan' in data:
                form_request.ic_assessment_and_plan = data.get('ic_assessment_and_plan')
            if 'discount' in data:
                discount = data.get('discount')
                if discount == '':
                    form_request.discount = None
                    form_request.discount_dict = None
                else:
                    discount_obj = Discount.query.get(discount)
                    form_request.discount = discount
                    form_request.discount_dict = discount_obj.to_dict()
            if 'preferred_plan' in data:
                form_request.preferred_plan = data.get('preferred_plan')
            if 'preferred_medications' in data:
                form_request.preferred_medications = data.get('preferred_medications')
            if 'starter_pack' in data:
                form_request.starter_pack = data.get('starter_pack')
            if 'pb_invoice_id' in data:
                pb_invoice_id = data.get('pb_invoice_id')
                pb_invoice =  PbInvoice.query.get(pb_invoice_id)
                if pb_invoice:
                    form_request.pb_invoice = pb_invoice

            db.session.commit()
            return jsonify({"message": "Form request updated successfully", "form_request": form_request.to_dict() | {"form_count": form_count}, "payload": data}), 200
        else:
            return jsonify({"error": "No form request record found"}), 404

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

@form_request_routes.route('/form-requests/refresh-ai-prompts/<uuid:form_request_id>', methods=['PUT'])
@api_key_required
@token_required
def refresh_ai_prompts(current_user, form_request_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body payload is missing"}), 400

    try:
        column_name = data.get("column_name")
        form_request = FormRequest.query.get(form_request_id)
        form_count = FormRequest.query.filter_by(client_record_id=form_request.client_record_id).count()

        if form_request:
            process_prompt_refresh_endpoint(form_request, column_name)
            return jsonify({"message": "Content refreshed successfully.", "form_request": form_request.to_dict() | {"form_count": form_count}, "payload": data})
        else:
            return jsonify({"error": "Form Request not found."})

    except Exception as e:
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

@form_request_routes.route('/form-requests/sync-forms/<form_id>', methods=['GET'])
@api_key_required
@token_required
def sync_forms(current_user, form_id):
    try:
        save_form_requests_to_db.apply_async(args=[form_id])
        # save_form_requests_to_db(form_id)
        return jsonify({"message": "Form refresh job queued successfully."})
    except Exception as e:
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

@form_request_routes.route('/form-requests/place-new-order/<uuid:form_request_id>', methods=['PUT'])
@api_key_required
@token_required
def placed_new_order(current_user, form_request_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body payload is missing"}), 400

    try:
        form_request = FormRequest.query.get(form_request_id)
        if not form_request:
            return jsonify({"error": "No form request record found"}), 404

        form_count = FormRequest.query.filter_by(client_record_id=form_request.client_record_id).count()
        if form_request.status == "Reviewed":
            if 'medication' in data:
                form_request.medication = data.get('medication')
            if 'goals' in data:
                form_request.goals = data.get('goals')
            if 'dose' in data:
                form_request.dose = data.get('dose')
            if 'preferred_plan' in data:
                form_request.preferred_plan = data.get('preferred_plan')
            placed_order = form_request.order
            if placed_order and not placed_order.added_to_sheet:
                orders = placed_order.child_orders.all()
                for order in orders:
                    db.session.delete(order)
                db.session.delete(placed_order)
                db.session.commit()
                package = form_request.package
                orders = generate_orders(form_request, PLAN_MAP[package.plan], datetime.utcnow(), False)
                if orders:
                    return jsonify({"message": "Order Updated successfully", "form_request": form_request.to_dict() | {"form_count": form_count}}), 200
                else:
                    db.session.rollback()
                    return jsonify({"warning": "Something went wrong with PB, please try again in a few seconds", "form_request": form_request.to_dict() | {"form_count": form_count}}), 409

        return jsonify({"warning": "Something went wrong with PB, please try again in a few seconds"}), 409

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500