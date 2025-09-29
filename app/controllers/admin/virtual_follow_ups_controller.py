import logging
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy import exc, or_, desc, asc
from sqlalchemy.sql import func
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError
from app.models import VirtualFollowUp, ClientRecord, PbPackage, DISCOUNTS, Package, User, PbSession, PbInvoice
from app.services import (
    send_email,
    create_session_note,
    create_invoice,
    sync_form_requests,
    get_client_invoices,
    plan_change_email_and_medication_switch,
    get_invoice,
    delete_client_invoice,
    update_session_note
)
from app.database import db
from app.helpers.login_helper import api_key_required, token_required
from app.helpers.ai_summariser_vf import process_prompt_refresh_endpoint
from sqlalchemy import or_
from app.workers.jobs.practice_better_job import save_form_requests_to_db, get_latest_paid_invoice, get_paid_invoice_date_amount

virtual_follow_up_routes = Blueprint('virtual_follow_up_routes', __name__)
logger = logging.getLogger(__name__)

@virtual_follow_up_routes.route('/virtual-follow-ups', methods=['GET'])
@api_key_required
@token_required
def get_form_requests(current_user):
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    client_record_id = request.args.get('client_record_id')
    completed_gte = request.args.get('completed_gte', '').strip()
    completed_lte = request.args.get('completed_lte', '').strip()
    status = request.args.get('status', '').strip()
    first_name = request.args.get('first_name', '').strip()
    last_name = request.args.get('last_name', '').strip()
    consultant_id = request.args.get('consultant_id', '').strip()
    email = request.args.get('email', '').strip()
    form_completed  = request.args.get('form_completed', '').strip()
    download = request.args.get('download', '').strip()
    session_exists = request.args.get('session_exists', '').strip()

    session_date_gte = request.args.get('session_date_gte', '').strip()
    session_date_lte = request.args.get('session_date_lte', '').strip()

    sort_by = request.args.get('sort_by', 'created_at').strip()
    sort_order = request.args.get('sort_order', 'desc').strip()

    form_request_query = VirtualFollowUp.query

    if first_name:
        ids = ClientRecord.query.filter(
            ClientRecord.first_name.ilike(f'%{first_name}%'),
        ).all()
        id_list = [record.id for record in ids]
        form_request_query = form_request_query.filter(VirtualFollowUp.client_record_id.in_(id_list))

    if last_name:
        ids = ClientRecord.query.filter(
            ClientRecord.last_name.ilike(f'%{last_name}%'),
        ).all()
        id_list = [record.id for record in ids]
        form_request_query = form_request_query.filter(VirtualFollowUp.client_record_id.in_(id_list))

    if email:
        ids = ClientRecord.query.filter(ClientRecord.email.ilike(f'%{email}%')).all()
        id_list = [record.id for record in ids]
        form_request_query = form_request_query.filter(VirtualFollowUp.client_record_id.in_(id_list))

    if status:
        form_request_query = form_request_query.filter_by(status=status)

    if client_record_id:
        form_request_query = form_request_query.filter_by(client_record_id=client_record_id)

    if completed_gte or completed_lte:
        try:
            completed_gte_date = datetime.strptime(completed_gte, '%m/%d/%Y').date() if completed_gte else None
            completed_lte_date = datetime.strptime(completed_lte, '%m/%d/%Y').date() if completed_lte else None

            if completed_gte_date and completed_lte_date and completed_gte_date > completed_lte_date:
                return jsonify({"error": "completed_gte cannot be after completed_lte."}), 400

            if completed_gte_date and completed_lte_date:
                form_request_query = form_request_query.filter(VirtualFollowUp.completed_at.between(completed_gte_date, completed_lte_date))
            elif completed_gte_date:
                form_request_query = form_request_query.filter(VirtualFollowUp.completed_at >= completed_gte_date)
            elif completed_lte_date:
                form_request_query = form_request_query.filter(VirtualFollowUp.completed_at <= completed_lte_date)

        except ValueError:
            return jsonify({"error": "Invalid date format. Use MM/DD/YYYY."}), 400

    if consultant_id:
        user = User.query.filter_by(pb_consultant_id=consultant_id).first()
        form_request_query = form_request_query.filter_by(user_id=user.id)

    if session_date_gte or session_date_lte:
        try:
            session_date_gte_parsed = datetime.strptime(session_date_gte, '%m/%d/%Y') if session_date_gte else None
            session_date_lte_parsed = datetime.strptime(session_date_lte, '%m/%d/%Y') if session_date_lte else None

            if session_date_gte_parsed and session_date_lte_parsed and session_date_gte_parsed > session_date_lte_parsed:
                return jsonify({"error": "session_date_gte cannot be after session_date_lte."}), 400

            if session_date_gte_parsed and session_date_lte_parsed:
                session_date_gte_parsed = session_date_gte_parsed.replace(hour=0, minute=0, second=0, microsecond=0)
                session_date_lte_parsed = session_date_lte_parsed.replace(hour=23, minute=59, second=59, microsecond=999999)
                print(f"Start Date (GTE): {session_date_gte_parsed}")
                print(f"End Date (LTE): {session_date_lte_parsed}")
                form_request_query = form_request_query.join(VirtualFollowUp.pb_session).filter(PbSession.session_date.between(session_date_gte_parsed, session_date_lte_parsed))

            elif session_date_gte_parsed:
                form_request_query = form_request_query.join(VirtualFollowUp.pb_session).filter(PbSession.session_date >= session_date_gte_parsed)
            elif session_date_lte_parsed:
                form_request_query = form_request_query.join(VirtualFollowUp.pb_session).filter(PbSession.session_date <= session_date_lte_parsed)

        except ValueError:
            return jsonify({"error": "Invalid date format for session_date. Use MM/DD/YYYY."}), 400

    if form_completed:
        form_request_query = form_request_query.filter(VirtualFollowUp.completed==form_completed)
    if  session_exists == 'true':
        form_request_query = form_request_query.filter(VirtualFollowUp.pb_session != None)
    elif session_exists == 'false':
        form_request_query = form_request_query.filter(VirtualFollowUp.pb_session == None)

    if download == 'true':
        response_data = [record.to_dict() for record in form_request_query.all()]
        keys_to_remove = {'form_request_id', 'created_at', 'updated_at', 'pb_invoice', 'trustpilot_status', 'id', 'consultant_id', 'form_id', 'pb_consultant_id',''}
        formatted_data = []

        for data in response_data:
            filtered_data = {key: value for key, value in data.items() if key not in keys_to_remove}
            formatted_data.append({
            key: 'YES' if value is True else 'NO' if value is False
            else (
                f"https://my.practicebetter.io/#/p/clients/{data['client_record_id']}" if key == 'client_record_id'
                else (
                    f"https://my.practicebetter.io/#/p/clients/{data['client_record_id']}/notes/{data['order_note_id']}" if key == 'order_note_id' and data['order_note_id'] != None
                    else (
                        f"https://my.practicebetter.io/#/p/clients/{data['client_record_id']}/notes/{data['session_note_id']}" if key == 'session_note_id' and data['session_note_id'] != None
                        else value)))
            for key, value in filtered_data.items()
        })
        return jsonify(formatted_data), 200

    column = getattr(VirtualFollowUp, sort_by, None)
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
            "prev_page": url_for('virtual_follow_up_routes.get_form_requests', page=form_request_paginated.prev_num, per_page=per_page, _external=True) if form_request_paginated.has_prev else None,
            "next_page": url_for('virtual_follow_up_routes.get_form_requests', page=form_request_paginated.next_num, per_page=per_page, _external=True) if form_request_paginated.has_next else None,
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

@virtual_follow_up_routes.route('/virtual-follow-ups/<uuid:session_id>', methods=['GET'])
@api_key_required
@token_required
def get_form_request(current_user, session_id):
    try:
        session = PbSession.query.get(session_id)

        if session.virtual_follow_up:
            form_request = VirtualFollowUp.query.get(session.virtual_follow_up.id)
            if form_request:
                invoices, has_more = get_client_invoices(form_request.client_record_id)
                invoice = get_latest_paid_invoice(invoices)
                paid_date, paid_amount, invoice_created = get_paid_invoice_date_amount(invoice)
                form_request = form_request.to_dict()
                data = {    **form_request,
                                'last_paid_invoice': paid_date,
                                'invoice_paid_amount': paid_amount,
                                'invoice_created_at': invoice_created,
                                'no_order_required': session.no_order_required,
                                'pb_session_id': str(session.id)
                            }
                return jsonify({"message": "Form fetched successfully.", "form_request": data}), 200
        else:
            if session.session_type and "initial consultation" in session.session_type.lower():
                return jsonify({'error': [{"msg":"Form is not found", "loc": ["Initial Consultation"]}]}), 401

            new_form = VirtualFollowUp(
                client_record_id=session.client_record_id,
                form_id="6517100f59761126ff10ba53",
                user_id=current_user.id
            )
            db.session.add(new_form)
            db.session.commit()
            print("form_request created", new_form.id)
            if new_form:
                new_form.pb_session_id = session.id
                db.session.commit()

                session.virtual_follow_up_id = new_form.id
                db.session.commit()

                invoices, has_more = get_client_invoices(new_form.client_record_id)
                invoice = get_latest_paid_invoice(invoices)
                paid_date, paid_amount, invoice_created = get_paid_invoice_date_amount(invoice)
                new_form = new_form.to_dict()
                data = {    **new_form,
                                'last_paid_invoice': paid_date,
                                'invoice_paid_amount': paid_amount,
                                'invoice_created': invoice_created,
                                'no_order_required': session.no_order_required,
                                'pb_session_id': str(session.id)
                            }
                return jsonify({"message": "Form created successfully.", "form_request": data}), 200
            return jsonify({"error": "No form request record found"}), 404
    except Exception as e:
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500


@virtual_follow_up_routes.route('/virtual-follow-ups/send-task-email/<uuid:form_request_id>', methods=['PUT'])
@api_key_required
@token_required
def send_task_email(current_user, form_request_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body payload is missing"}), 400

    try:
        virtual_follow_up = VirtualFollowUp.query.get(form_request_id)
        if virtual_follow_up:
            client_record = virtual_follow_up.client_record
            # form_id = virtual_follow_up.form_request_id
            link = "https://zappy.practicebetter.io/#/64421e701e1676acd798901b/forms?f=6517100f59761126ff10ba53"
            send_email(client_record.go_high_level_id, "r8CHNKrJmN51hDR6qpqo", "Reminder: Please Update Your Progress for Your Monthly Follow-up", None, None, link)
            virtual_follow_up.status = "Form Pending"
            db.session.commit()
            return jsonify({"message": "Task email queued successfully", "form_request": virtual_follow_up.to_dict()}), 200
        else:
            return jsonify({"error": "No form request record found"}), 404

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

@virtual_follow_up_routes.route('/virtual-follow-ups/make-session-note/<uuid:form_request_id>', methods=['PUT'])
@api_key_required
@token_required
def make_session_note(current_user, form_request_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body payload is missing"}), 400

    try:
        form_request = VirtualFollowUp.query.get(form_request_id)
        if form_request:
            status = data.get('status', None)
            if status in ['Reviewed']:
                if form_request.status == "Reviewed":
                    return jsonify({"warning": "Form is locked. No futher actions can performed.", "form_request": form_request.to_dict()}), 409

                if form_request.form_id == "682778c49619e0b1d92cd376":
                    note_template_id = "687fdb3ca11144eb2c99c031"
                else:
                    note_template_id = "672d8037360fa7723652921f"

                plan_change_email_and_medication_switch(form_request.id)
                # seesion id for linking the progress note
                session_id = PbSession.query.filter_by(virtual_follow_up_id=form_request.id).first().session_id
                api_status, note_id = create_session_note(note_template_id, form_request.client_record_id, None, form_request, None, session_id)
                if api_status and note_id:
                    form_request.status = status
                    form_request.reviewed_by_user_id = current_user.id
                    form_request.session_note_id = note_id
                    form_request.has_session_note = True
                    db.session.commit()
                    return jsonify({"message": "Session Note created successfully", "form_request": form_request.to_dict()}), 200
                else:
                    return jsonify({"warning": "Something Went Wrong With PB, Please try again in few seconds", "form_request": form_request.to_dict()}), 409
            else:
               return jsonify({"error": "Status must be Reviewed"}), 404
        else:
            return jsonify({"error": "No form request record found"}), 404

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

@virtual_follow_up_routes.route('/virtual-follow-ups/update-session-notes/<uuid:form_request_id>', methods=['PUT'])
@api_key_required
@token_required
def update_pb_session_notes(current_user, form_request_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body payload is missing"}), 400

    try:
        form_request = VirtualFollowUp.query.get(form_request_id)
        if form_request:

            if form_request.form_id == "682778c49619e0b1d92cd376":
                note_template_id = "687fdb3ca11144eb2c99c031"
            else:
                note_template_id = "672d8037360fa7723652921f"

            if 'medication' in data:
                form_request.medication = data.get('medication')
            if 'dose' in data:
                form_request.dose = data.get('dose')
            if 'pt_notes' in data:
                form_request.pt_notes = data.get('pt_notes')
            if 'message_to_patient' in data:
                form_request.message_to_patient = data.get('message_to_patient')
            if 'vf_interval_history' in data:
                form_request.vf_interval_history = data.get('vf_interval_history')
            if 'vf_weight_loss_history' in data:
                form_request.vf_weight_loss_history = data.get('vf_weight_loss_history')
            if 'new_medication' in data:
                form_request.new_medication = data.get('new_medication')
            if 'new_dose' in data:
                form_request.new_dose = data.get('new_dose')
            if 'discontinue_medication' in data:
                form_request.discontinue_medication = data.get('discontinue_medication')
                form_request.order_date = None
            if 'order_date' in data:
                if data.get('order_date'):
                    form_request.order_date = datetime.strptime(data.get('order_date'), '%m/%d/%Y')
                    form_request.pb_session.no_order_required = False
                else:
                    form_request.order_date = None
                    form_request.pb_session.no_order_required = True
            db.session.commit()

            if form_request.status == "Reviewed":
                api_status, note_id = update_session_note(note_template_id, form_request.client_record_id, None, form_request, None)
                if api_status and note_id:
                    return jsonify({"message": "Session Note Updated successfully", "form_request": form_request.to_dict()}), 200
                else:
                    return jsonify({"warning": "Something Went Wrong With PB, Please try again in few seconds", "form_request": form_request.to_dict()}), 409
            else:
                return jsonify({"error": "Status must be 'Reviewed'"}), 404
        else:
            return jsonify({"error": "No form request record found"}), 404

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500


@virtual_follow_up_routes.route('/virtual-follow-ups/status-update', methods=['PUT'])
@api_key_required
@token_required
def status_update(current_user):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body payload is missing"}), 400

    try:
        form_ids = data.get('ids')
        new_status = data.get('status')
        if not isinstance(form_ids, list):
            return jsonify({"error": "Invalid 'ids' format. It should be a list."}), 400

        if not form_ids:
            return jsonify({"error": "No form IDs provided."}), 400

        updated_count = VirtualFollowUp.query.filter(VirtualFollowUp.id.in_(form_ids)).update({"status": new_status}, synchronize_session=False)
        db.session.commit()
        return jsonify({"message": f"Marked {updated_count} forms as {new_status} successfully."})

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500


@virtual_follow_up_routes.route('/virtual-follow-ups/drop-downs/<uuid:form_request_id>', methods=['GET'])
@api_key_required
@token_required
def drop_downs(current_user, form_request_id):
    form_request = VirtualFollowUp.query.get(form_request_id)
    packages = list({package.plan for package in Package.query.all()})
    client_record = form_request.client_record

    discount = [
        {'name': DISCOUNTS[discount_key], 'selected': (DISCOUNTS[discount_key] == form_request.discount)}
        for discount_key in DISCOUNTS.keys()
    ]
    preffered_plan = []
    for package in packages:
        preffered_plan.append({
            'name': package,
            'selected': (package == form_request.preferred_plan)  # Check against the selected package ID
        })

    return jsonify({"discount": discount, 'preffered_plan': preffered_plan}), 200

@virtual_follow_up_routes.route('/virtual-follow-ups/<uuid:form_request_id>', methods=['PUT'])
@api_key_required
@token_required
def update_form_request(current_user, form_request_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body payload is missing"}), 400

    try:
        form_request = VirtualFollowUp.query.get(form_request_id)

        # if form_request.status == 'Reviewed':
        #     return jsonify({"warning": "Form is locked. No futher actions can performed."}), 409

        if 'pb_session_id' in data:
            pb_session_id = data.get('pb_session_id')
            session = PbSession.query.get(pb_session_id)
            if session:
                if 'no_order_required' in data:
                    session.no_order_required = data.get('no_order_required')

        if form_request:
            if 'trustpilot_status' in data:
                form_request.trustpilot_status = data.get('trustpilot_status')
            if 'submit' in data:
                form_request.submit = data.get('submit')
            if 'medication' in data:
                form_request.medication = data.get('medication')
            if 'goals' in data:
                form_request.goals = data.get('goals')
            if 'order_date' in data:
                if data.get('order_date'):
                    form_request.order_date = datetime.strptime(data.get('order_date'), '%m/%d/%Y')
                else:
                    form_request.order_date = None
            if 'dose' in data:
                form_request.dose = data.get('dose')
            if 'pt_notes' in data:
                form_request.pt_notes = data.get('pt_notes')
            if 'message_to_patient' in data:
                form_request.message_to_patient = data.get('message_to_patient')
            if 'vf_interval_history' in data:
                form_request.vf_interval_history = data.get('vf_interval_history')
            if 'vf_weight_loss_history' in data:
                form_request.vf_weight_loss_history = data.get('vf_weight_loss_history')
            if 'new_medication' in data:
                form_request.new_medication = data.get('new_medication')
            if 'new_dose' in data:
                form_request.new_dose = data.get('new_dose')
            if 'new_plan' in data:
                form_request.new_plan = data.get('new_plan')
            if 'new_goals' in data:
                form_request.new_goals = data.get('new_goals')

            if 'discontinue_medication' in data:
                form_request.discontinue_medication = data.get('discontinue_medication')
            if 'pb_invoice_id' in data:
                pb_invoice_id = data.get('pb_invoice_id')
                pb_invoice =  PbInvoice.query.get(pb_invoice_id)
                if pb_invoice:
                    form_request.pb_invoice = pb_invoice
                    if form_request.pb_session:
                        form_request.pb_session.pb_invoice = pb_invoice

            if 'combo_medication' in data:
                form_request.combo_medication = data.get('combo_medication')
            if 'switch_to_combo_medication' in data:
                form_request.switch_to_combo_medication = data.get('switch_to_combo_medication')

            # db.session.flush()
            db.session.commit()
            return jsonify({"message": "Form request updated successfully", "form_request": form_request.to_dict(), "payload": data}), 200
        else:
            return jsonify({"error": "No form request record found"}), 404

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

@virtual_follow_up_routes.route('/virtual-follow-ups/refresh-ai-prompts/<uuid:form_request_id>', methods=['PUT'])
@api_key_required
@token_required
def refresh_ai_prompts(current_user, form_request_id):
    from app.helpers.ai_summariser_vf import make_weight_loss_history
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body payload is missing"}), 400

    try:
        column_name = data.get("column_name")
        form_request = VirtualFollowUp.query.get(form_request_id)
        if form_request:
            if column_name == "vf_weight_loss_history":
                make_weight_loss_history(form_request_id)
                return jsonify({"message": "Content refresed successfully.", "form_request": form_request.to_dict(), "payload": data})
            else:
                process_prompt_refresh_endpoint(form_request, column_name)
                return jsonify({"message": "Content refresed successfully.", "form_request": form_request.to_dict(), "payload": data})
        else:
            return jsonify({"error": "Form Request not found."})

    except Exception as e:
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

@virtual_follow_up_routes.route('/virtual-follow-ups/sync-forms/<form_id>', methods=['GET'])
@api_key_required
@token_required
def sync_forms(current_user, form_id):
    try:
        save_form_requests_to_db.apply_async(args=[form_id])
        # save_form_requests_to_db(form_id)
        return jsonify({"message": "Form refresh job queued successfully."})
    except Exception as e:
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500