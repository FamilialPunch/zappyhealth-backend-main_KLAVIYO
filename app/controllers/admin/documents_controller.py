import logging
import uuid
from flask import Blueprint, jsonify, request, url_for
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import or_
from app.database import db
from werkzeug.utils import secure_filename
from app.services import upload_file_to_s3
from app.models import Document, ClientRecord
from sqlalchemy import  desc, asc
from app.helpers.login_helper import token_required, api_key_required
from app.workers import update_client_tag

document_routes = Blueprint('document_routes', __name__)
logger = logging.getLogger(__name__)

@api_key_required
@document_routes.route('/upload-documents', methods=['POST'])
def upload_files():
    try:
        if 'files' not in request.files or not request.form.get('email'):
            return jsonify({"error": "Files and Email are required."}), 400

        email = request.form['email']
        client_record = ClientRecord.query.filter_by(email=email).first()
        if not client_record:
            return jsonify({"error": "ClientRecord not found."}), 404

        files = request.files.getlist('files')
        uploaded_files = []
        file_uploaded = False

        for file in files:
            if file.filename == '':
                continue

            original_file_name = secure_filename(file.filename)
            file_uuid = str(uuid.uuid4())
            file_extension = file.filename.rsplit('.', 1)[-1] if '.' in file.filename else ''
            s3_file_name = f"{file_uuid}.{file_extension}" if file_extension else file_uuid
            file_url = upload_file_to_s3(file, client_record, s3_file_name)
            document = Document(
                id=file_uuid,
                file_name=original_file_name,
                url=file_url,
                resource=client_record.__class__.__name__,
                resource_id=str(client_record.id)
            )
            db.session.add(document)
            uploaded_files.append({
                "original_file_name": original_file_name,
                "s3_file_name": s3_file_name,
                "url": file_url
            })
            file_uploaded = True

        db.session.commit()

        if file_uploaded:
            client_record.id_uploaded = True
            client_record.id_verification_reminder_sent_at = None
            db.session.commit()
            update_client_tag.apply_async(args=[client_record.id, "67ac7b20105dfa0e047aa322", "remove"])

        return jsonify({"message": "Files uploaded successfully.", "uploaded_files": uploaded_files}), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"error": f"Failed to save document metadata: {str(e)}"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@document_routes.route('/documents', methods=['GET'])
@api_key_required
@token_required
def get_documents(current_user):
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        file_name = request.args.get('file_name', '').strip()
        resource = request.args.get('resource', '').strip()
        resource_id = request.args.get('resource_id', '').strip()
        sort_by = request.args.get('sort_by', 'created_at').strip()
        sort_order = request.args.get('sort_order', 'desc').strip()
        client_record_id = request.args.get('client_record_id', '').strip()
        query = Document.query

        if client_record_id:
            query = query.filter_by(resource="ClientRecord", resource_id=client_record_id)
        if file_name:
            query = query.filter(Document.file_name.ilike(f"%{file_name}%"))
        if resource:
            query = query.filter(Document.resource.ilike(f"%{resource}%"))
        if resource_id:
            query = query.filter(Document.resource_id.ilike(f"%{resource_id}%"))

        column = getattr(Document, sort_by, None)
        if column is None:
            return jsonify({"error": f"Invalid sort column: {sort_by}"}), 400

        order_func = desc if sort_order == 'desc' else asc
        query = query.order_by(order_func(column))
        documents_paginated = query.paginate(page=page, per_page=per_page, error_out=False)
        documents_json = [document.to_dict() for document in documents_paginated.items]
        pagination_data = {
            "total_count": documents_paginated.total,
            "page": page,
            "per_page": per_page,
            "total_pages": documents_paginated.pages,
            "prev_page": url_for('document_routes.get_documents', page=documents_paginated.prev_num, per_page=per_page) if documents_paginated.has_prev else None,
            "next_page": url_for('document_routes.get_documents', page=documents_paginated.next_num, per_page=per_page) if documents_paginated.has_next else None,
        }
        response_data = {
            "documents": documents_json,
            "pagination": pagination_data
        }
        return jsonify(response_data), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error retrieving documents: {str(e)}")
        return jsonify({"error": "Database Error"}), 500
    except Exception as e:
        logger.error(f"Error retrieving documents: {str(e)}")
        return jsonify({"error": "Internal Server Error"}), 500