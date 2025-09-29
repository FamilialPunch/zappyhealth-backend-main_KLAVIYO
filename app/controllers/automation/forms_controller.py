import logging
from flask import Blueprint, jsonify, request
from datetime import datetime

from app.models import  FormRequest, VirtualFollowUp, ClientRecord
from app.database import db
from app.helpers.login_helper import api_key_required

client_form_automation_routes = Blueprint('client_form_automation_routes', __name__)

def process_submissions(query, submission_type):
    submissions = []
    results = query.all()
    for item in results:
        submission = {
            "type": submission_type,
            "form_id": item.form_id,
            "completed_at": item.completed_at,
            "completed":item.completed,
            "medication": item.medication,
            "dose": item.dose,
            "goals": item.goals,
            "status": item.status,
            "form_request_data":item.form_request_data
        }
        submissions.append(submission)
    return submissions

@client_form_automation_routes.route('/api/forms/submissions', methods=['GET'])
@api_key_required
def get_client_submitted_form():
    try:
        client_id = request.args.get('client_id')
        form_type = request.args.get('form_type')

        if not client_id:
            return jsonify({"error": "ClientRecordId is required. FormType's are IC and FollowUp."}), 404

        form_requests = []
        virtual_follow_ups = []
        if form_type:
            if form_type == 'IC':
                form_requests_query = FormRequest.query.filter_by(client_record_id=client_id, completed=True)
                form_requests += process_submissions(form_requests_query, "IC")
            elif form_type == "FollowUp":
                virtual_follow_ups_query = VirtualFollowUp.query.filter_by(client_record_id=client_id, completed=True)
                virtual_follow_ups += process_submissions(virtual_follow_ups_query, "FollowUp")
        else:
            form_requests_query = FormRequest.query.filter_by(client_record_id=client_id, completed=True)
            virtual_follow_ups_query = VirtualFollowUp.query.filter_by(client_record_id=client_id, completed=True)
            form_requests = process_submissions(form_requests_query, "IC")
            virtual_follow_ups = process_submissions(virtual_follow_ups_query, "FollowUp")

        return jsonify({
            "form_request": form_requests,
            "virtual_follow_up": virtual_follow_ups
        }), 200

    except Exception as e:
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500

