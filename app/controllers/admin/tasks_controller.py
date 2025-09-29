import logging
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import desc, asc, or_
from app.database import db
from app.models import Task, ClientRecord, TaskComment
from app.helpers.login_helper import token_required, api_key_required
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError

task_routes = Blueprint('task_routes', __name__)
logger = logging.getLogger(__name__)


@task_routes.route('/admin-tasks/clients/search', methods=['GET'])
@api_key_required
@token_required
def search_clients(current_user):
    try:
        search_text = request.args.get('search_text', '').strip()
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)

        query = ClientRecord.query

        if search_text:
            like_pattern = f"%{search_text}%"
            query = query.filter(
                or_(
                    ClientRecord.first_name.ilike(like_pattern),
                    ClientRecord.last_name.ilike(like_pattern),
                    ClientRecord.email.ilike(like_pattern),
                    ClientRecord.mobile_phone.ilike(like_pattern)
                )
            )

        client_records = query.paginate(page=page, per_page=per_page)
        client_records_json = [record.to_dict() for record in client_records.items]

        pagination_data = {
            "total_count": client_records.total,
            "page": page,
            "per_page": per_page,
            "total_pages": client_records.pages,
            "prev_page": url_for('task_routes.search_clients', page=client_records.prev_num, per_page=per_page) if client_records.has_prev else None,
            "next_page": url_for('task_routes.search_clients', page=client_records.next_num, per_page=per_page) if client_records.has_next else None,
        }

        response_data = {
            "clients": client_records_json,
            "pagination": pagination_data
        }

        return jsonify(response_data), 200

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error searching clients: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error searching clients: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500


# -----------------------------
# CREATE Task
# -----------------------------
@task_routes.route('/admin-tasks', methods=['POST'])
@api_key_required
@token_required
def create_task(current_user):
    data = request.get_json()
    try:
        task = Task(
            title=data.get('title'),
            body=data.get('body'),
            status=data.get('status', 'created'),
            created_by_id=current_user.id,
            assigned_to_id=data.get('assigned_to_id', current_user.id),
            related_table=data.get('related_table', "ClientRecord"),  # "client_record", "order", "session"
            related_id=data.get('related_id'),
            due_date=data.get('due_date'),
            logs=[{
                "status": "created",
                "created_by": str(current_user.id),
                "assigned_to": str(data.get('assigned_to_id', current_user.id)),
                "timestamp": str(datetime.utcnow())
            }]
        )

        db.session.add(task)
        db.session.commit()
        logger.info(f"Task {task.id} created by {current_user.id}")
        return jsonify({"message": "Task created successfully", "task": task.to_dict()}), 201

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error creating task: {str(e)}")
        return jsonify({"error": str(e)}), 500


# -----------------------------
# GET Task by ID
# -----------------------------
@task_routes.route('/admin-tasks/<uuid:task_id>', methods=['GET'])
@api_key_required
@token_required
def get_task(current_user, task_id):
    try:
        task = Task.query.get(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404
        return task.to_dict(), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error retrieving task: {str(e)}")
        return jsonify({"error": str(e)}), 500


# -----------------------------
# UPDATE Task
# -----------------------------
@task_routes.route('/admin-tasks/<uuid:task_id>', methods=['PUT'])
@api_key_required
@token_required
def update_task(current_user, task_id):
    data = request.get_json()
    print(data)
    try:
        task = Task.query.get(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404

        print(data)
        updated_fields = []

        if 'title' in data and data['title'] != task.title:
            task.title = data['title']
            updated_fields.append('title')
        if 'body' in data and data['body'] != task.body:
            task.body = data['body']
            updated_fields.append('body')
        if 'related_id' in data and data['related_id'] != task.related_id:
            task.related_id = data['related_id']
            updated_fields.append('related_id')
        if 'status' in data and data['status'] != task.status:
            task.status = data['status']
            updated_fields.append('status')
            task.logs.append({
                "status": task.status,
                "updated_by": str(current_user.id),
                "timestamp": str(datetime.utcnow())
            })
        if 'assigned_to_id' in data and data['assigned_to_id'] != str(task.assigned_to_id):
            task.assigned_to_id = data['assigned_to_id']
            updated_fields.append('assigned_to_id')
            task.logs.append({
                "assigned_to": data['assigned_to_id'],
                "updated_by": str(current_user.id),
                "timestamp": str(datetime.utcnow())
            })
        db.session.commit()
        logger.info(f"Task {task.id} updated fields: {updated_fields} by {current_user.id}")
        return jsonify({"message": "Task updated successfully", "task": task.to_dict()}), 200

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error updating task: {str(e)}")
        return jsonify({"error": str(e)}), 500


# -----------------------------
# DELETE Task
# -----------------------------
@task_routes.route('/admin-tasks/<uuid:task_id>', methods=['DELETE'])
@api_key_required
@token_required
def delete_task(current_user, task_id):
    try:
        task = Task.query.get(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404

        db.session.delete(task)
        db.session.commit()
        logger.info(f"Task {task.id} deleted by {current_user.id}")
        return jsonify({"message": "Task deleted successfully"}), 200

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error deleting task: {str(e)}")
        return jsonify({"error": str(e)}), 500


# -----------------------------
# GET multiple Tasks with Pagination & Filtering
# -----------------------------
@task_routes.route('/admin-tasks', methods=['GET'])
@api_key_required
@token_required
def get_tasks(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status = request.args.get('status', '').strip()
        title = request.args.get('title', '').strip()
        related_table = request.args.get('related_table', '').strip()
        sort_by = request.args.get('sort_by', 'created_at').strip()
        sort_order = request.args.get('sort_order', 'desc').strip()
        search_text = request.args.get('search_text', '').strip()
        assigned_to_id = request.args.get('assigned_to_id', '').strip()

        # if current_user.role != 'Super Admin':
        #     query = Task.query.filter(
        #         or_(
        #             Task.created_by_id==current_user.id,
        #             Task.assigned_to_id==current_user.id
        #         )
        #     )
        query = Task.query

        if assigned_to_id:
            query = query.filter(Task.assigned_to_id == assigned_to_id)
        if status:
            query = query.filter(Task.status.ilike(f"%{status}%"))
        if title:
            query = query.filter(Task.title.ilike(f"%{title}%"))
        if related_table:
            query = query.filter(Task.related_table == related_table)

        if search_text:
            query = query.filter(
                or_(
                    Task.title.ilike(f"%{search_text}%"),
                    Task.body.ilike(f"%{search_text}%")
                )
            )
        column = getattr(Task, sort_by)
        order_func = desc if sort_order == 'desc' else asc
        tasks_paginated = query.order_by(order_func(column)).paginate(page=page, per_page=per_page)
        tasks_json = [task.to_dict() for task in tasks_paginated.items]

        pagination_data = {
            "total_count": tasks_paginated.total,
            "page": page,
            "per_page": per_page,
            "total_pages": tasks_paginated.pages,
            "prev_page": url_for('task_routes.get_tasks', page=tasks_paginated.prev_num, per_page=per_page) if tasks_paginated.has_prev else None,
            "next_page": url_for('task_routes.get_tasks', page=tasks_paginated.next_num, per_page=per_page) if tasks_paginated.has_next else None,
        }

        return jsonify({"tasks": tasks_json, "pagination": pagination_data}), 200

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error retrieving tasks: {str(e)}")
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        logger.error(f"Error retrieving tasks: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500

@task_routes.route('/admin-tasks/<task_id>/comments', methods=['POST'])
@api_key_required
@token_required
def add_comment(current_user, task_id):
    data = request.get_json()
    comment_text = data.get('comment', '').strip()

    if not comment_text:
        return jsonify({"error": "Comment text is required"}), 400

    try:
        task = Task.query.get(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404

        comment = TaskComment(task_id=task.id, user_id=current_user.id, comment=comment_text)
        db.session.add(comment)
        db.session.commit()
        return jsonify({"message": "Comment added successfully", "comment": comment.to_dict()}), 201

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error adding comment: {str(e)}")
        return jsonify({"error": str(e)}), 500


# -----------------------------
# GET all comments for a Task
# -----------------------------
@task_routes.route('/admin-tasks/<uuid:task_id>/comments', methods=['GET'])
@api_key_required
@token_required
def get_comments(current_user, task_id):
    try:
        task = Task.query.get(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404

        comments = [c.to_dict() for c in task.comments]
        return jsonify({"comments": comments}), 200

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error retrieving comments: {str(e)}")
        return jsonify({"error": str(e)}), 500


# -----------------------------
# UPDATE a comment
# -----------------------------
@task_routes.route('/admin-tasks/comments/<comment_id>', methods=['PUT'])
@api_key_required
@token_required
def update_comment(current_user, comment_id):
    data = request.get_json()
    new_text = data.get('comment', '').strip()

    if not new_text:
        return jsonify({"error": "Comment text is required"}), 400

    try:
        comment = TaskComment.query.get(comment_id)
        if not comment:
            return jsonify({"error": "Comment not found"}), 404

        # Only creator can edit
        if comment.user_id != current_user.id:
            return jsonify({"error": "Permission denied"}), 403

        comment.comment = new_text
        comment.updated_at = datetime.utcnow()
        db.session.commit()

        return jsonify({"message": "Comment updated successfully", "comment": comment.to_dict()}), 200

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error updating comment: {str(e)}")
        return jsonify({"error": str(e)}), 500
