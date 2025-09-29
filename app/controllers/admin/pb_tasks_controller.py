import logging
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import or_, desc, asc
from app.database import db
from app.models import PbTask, User, ClientRecord
from app.helpers.login_helper import token_required, api_key_required
from app.helpers.practice_better_helper import create_virtual_session_for_tasks
from app.services import refresh_practice_better_auth_token, mark_task_complete

pb_task_routes = Blueprint('pb_task_routes', __name__)
logger = logging.getLogger(__name__)

@pb_task_routes.route('/tasks/status-update', methods=['PUT'])
@api_key_required
@token_required
def status_update(current_user):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body payload is missing"}), 400

    try:
        task_ids = data.get('ids')
        if not isinstance(task_ids, list):
            return jsonify({"error": "Invalid 'ids' format. It should be a list."}), 400

        if not task_ids:
            return jsonify({"error": "No form IDs provided."}), 400
        tasks = PbTask.query.filter(PbTask.id.in_(task_ids)).all()
        for task in tasks:
            mark_task_complete(task.pb_task_id)
            task.completed = True
            db.session.commit()
        return jsonify({"message": f"Tasks marked completed successfully."})
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"An unexpected error occurred: {e}"}), 500

@pb_task_routes.route('/tasks/<uuid:task_id>', methods=['GET'])
@api_key_required
@token_required
def get_task(current_user, task_id):
    try:
        task = PbTask.query.get(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404
        return task.to_dict(), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error retrieving task: {str(e)}")
        return jsonify({"error": "Database Error"}), 500

@pb_task_routes.route('/tasks', methods=['POST'])
@api_key_required
@token_required
def create_task(current_user):
    data = request.get_json()
    try:
        task = PbTask(
            pb_task_id=data.get('pb_task_id'),
            user_id=data.get('user_id'),  # Optional user ID
            client_record_id=data['client_record_id'],
            due_date=data.get('due_date'),
            duration=data.get('duration'),
            completed=data.get('completed', False),
            past_due=data.get('past_due', False),
            all_day=data.get('all_day', False),
            reminder_type=data.get('reminder_type'),
            priority=data.get('priority'),
            title=data.get('title'),
            notes=data.get('notes'),
            task_meta_data=data.get('task_meta_data', {})
        )
        db.session.add(task)
        db.session.commit()
        return jsonify({"message": "Task created successfully", "task": task.to_dict()}), 201
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error creating task: {str(e)}")
        return jsonify({"error": "Database Error"}), 500

@pb_task_routes.route('/tasks/<uuid:task_id>', methods=['PUT'])
@api_key_required
@token_required
def update_task(current_user, task_id):
    data = request.get_json()
    try:
        task = PbTask.query.get(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404

        # Update fields if provided in request
        if 'pb_task_id' in data:
            task.pb_task_id = data.get('pb_task_id')
        if 'user_id' in data:
            task.user_id = data.get('user_id')
        if 'client_record_id' in data:
            task.client_record_id = data.get('client_record_id')
        if 'due_date' in data:
            task.due_date = data.get('due_date')
        if 'duration' in data:
            task.duration = data.get('duration')
        if 'completed' in data:
            task.completed = data.get('completed')
        if 'past_due' in data:
            task.past_due = data.get('past_due')
        if 'all_day' in data:
            task.all_day = data.get('all_day')
        if 'reminder_type' in data:
            task.reminder_type = data.get('reminder_type')
        if 'priority' in data:
            task.priority = data.get('priority')
        if 'title' in data:
            task.title = data.get('title')
        if 'notes' in data:
            task.notes = data.get('notes')
        if 'task_meta_data' in data:
            task.task_meta_data = data.get('task_meta_data', {})

        db.session.commit()
        return jsonify({"message": "Task updated successfully", "task": task.to_dict()}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error updating task: {str(e)}")
        return jsonify({"error": "Database Error"}), 500

@pb_task_routes.route('/tasks/virtual-session/<uuid:task_id>', methods=['PUT'])
@api_key_required
@token_required
def virtual_session(current_user, task_id):
    data = request.get_json()
    try:
        task_ids = data.get('task_ids')
        tasks = PbTask.query.filter(PbTask.id.in_(task_ids)).all()
        if not tasks:
            return jsonify({"error": "Tasks are not found."}), 404

        responses = []
        for task in tasks:
            client_record = task.client_record
            if not client_record:
                print(f"No client record found for task ID {task.id}")
                continue

            response = create_virtual_session_for_tasks(client_record, task.pb_task_id)
            task.message = response
            db.session.commit()
            responses.append({"task_id": task.id, "response": response})
        return jsonify({"message": "Batch operation performed successfully.", "responses": responses}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error updating tasks with IDs {task_ids}: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Unexpected error in virtual session creation: {str(e)}")
        return jsonify({"error": "Unexpected Error"}), 500


@pb_task_routes.route('/tasks/<uuid:task_id>', methods=['DELETE'])
@api_key_required
@token_required
def delete_task(current_user, task_id):
    try:
        task = PbTask.query.get(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404

        db.session.delete(task)
        db.session.commit()
        return jsonify({"message": "Task deleted successfully"}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error deleting task: {str(e)}")
        return jsonify({"error": "Database Error"}), 500

@pb_task_routes.route('/tasks', methods=['GET'])
@api_key_required
@token_required
def get_tasks(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        search_text = request.args.get('search_text', '').strip()
        completed = request.args.get('completed', '').strip()
        consultant_id = request.args.get('consultant_id', '').strip()
        name = request.args.get('name', '').strip()
        email = request.args.get('email', '').strip()
        download = request.args.get('download', '').strip()
        sort_by = request.args.get('sort_by', 'created_at').strip()
        sort_order = request.args.get('sort_order', 'desc').strip()
        query = PbTask.query

        if email:
            client_record = ClientRecord.query.filter_by(email=email).first()
            if client_record:
                query = query.filter_by(client_record_id=client_record.id)
            else:
                return jsonify({"error": "No client record found with email!"}), 404

        if name:
            ids = ClientRecord.query.filter(
                or_(
                    ClientRecord.first_name.ilike(f'%{name}%'),
                    ClientRecord.last_name.ilike(f'%{name}%')
                )
            ).all()
            id_list = [record.id for record in ids]
            query = query.filter(PbTask.client_record_id.in_(id_list))


        if completed:
           query = query.filter_by(completed=completed)

        if consultant_id:
            user = User.query.filter_by(pb_consultant_id=consultant_id).first()
            query = query.filter_by(user_id=user.id)

        if search_text:
            search_text = f"%{search_text}%"
            tasks = query.filter(
                or_(
                    PbTask.pb_task_id.ilike(search_text),
                    PbTask.title.ilike(search_text),
                    PbTask.notes.ilike(search_text)
                )
            )

        column = getattr(PbTask, sort_by)
        order_func = desc if sort_order == 'desc' else asc
        query = query.order_by(order_func(column))

        if download:
            response_data = [record.to_dict() for record in query.all()]
        else:
            tasks = query.paginate(page=page, per_page=per_page)
            tasks_json = [record.to_dict() for record in tasks.items]
            pagination_data = {
                "total_count": tasks.total,
                "page": page,
                "per_page": per_page,
                "total_pages": tasks.pages,
                "prev_page": url_for('pb_task_routes.get_tasks', page=tasks.prev_num, per_page=per_page) if tasks.has_prev else None,
                "next_page": url_for('pb_task_routes.get_tasks', page=tasks.next_num, per_page=per_page) if tasks.has_next else None,
            }

            response_data = {
                "tasks": tasks_json,
                "pagination": pagination_data
            }

        return jsonify(response_data), 200
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback in case of database errors
        logger.error(f"Database error retrieving tasks: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving tasks: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500
