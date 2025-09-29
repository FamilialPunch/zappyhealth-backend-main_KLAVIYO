import os
import logging
from flask import Blueprint, jsonify, request
from app.database import db
from sqlalchemy import exc
from datetime import datetime, date
from app.helpers.error_handler_helper import pydantic_validattion_handler
from pydantic import ValidationError
import bcrypt
from sqlalchemy.exc import SQLAlchemyError
from app.models import  ClientRecord
from app.helpers.login_helper import api_key_required, intercom_signature_required
from app.helpers.users_helper import find_user
from app.helpers.api_log_helper import create_api_log, update_api_log
from app.services import *
from app.models import Order, PbInvoice, ClientRecord
from app.services import send_sms_and_email_for_identity_verification_link
from datetime import datetime, timedelta, timezone
from config import Config

canvas_routes = Blueprint('canvas_routes', __name__)
logger = logging.getLogger(__name__)

INTERCOM_CLIENT_SECRET = os.getenv("INTERCOM_APP_CLIENT_SECRET")
location_id = os.getenv("GO_HIGH_LEVEL_LOCATION_ID")

@canvas_routes.before_request
def log_request_info():
    print(f"Request Received: {request.method} {request.path} at {datetime.utcnow()}")
    print(f"Request Headers: {request.headers}")
    print(f"Request Body: {request.get_data()}")

    if request.method in ['PUT', 'POST']:
        pass
        # create_api_log(request)

@canvas_routes.after_request
def log_response_info(response):
    status = response.status_code
    response_data = response.get_data()
    print(f"Response Status: {status}")
    print(f"Response Data: {response_data}")

    if request.method in ['PUT', 'POST']:
        pass
        # update_api_log(status, response_data)
    return response

def humanize_timedelta(delta: timedelta) -> str:
    """Convert timedelta into human-friendly text like '2 hours ago'."""
    seconds = int(delta.total_seconds())
    if seconds < 60:
        return f"{seconds} seconds ago"
    elif seconds < 3600:
        minutes = seconds // 60
        return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
    elif seconds < 86400:
        hours = seconds // 3600
        return f"{hours} hour{'s' if hours > 1 else ''} ago"
    else:
        days = seconds // 86400
        return f"{days} day{'s' if days > 1 else ''} ago"

def system_links(client_record, location_id=None):
    components = [
        {
            "type": "text",
            "id": "links_header",
            "text": "🔗 Client Links",
            "style": "header",
            "align": "center",
        },
        {
            "type": "button",
            "id": "admin_link",
            "label": "ZappyHealth Admin",
            "style": "link",
            "action": {
                "type": "url",
                "url": f"https://admin.zappyhealth.com/customers/{client_record.id}"
            }
        },
        {
            "type": "button",
            "id": "pb_link",
            "label": "Practice Better",
            "style": "link",
            "action": {
                "type": "url",
                "url": f"https://my.practicebetter.io/#/p/clients/{client_record.id}"
            }
        },
    ]

    if getattr(client_record, "go_high_level_id", None) and location_id:
        components.append({
            "type": "button",
            "id": "ghl_link",
            "label": "GoHighLevel",
            "style": "link",
            "action": {
                "type": "url",
                "url": f"https://app.gohighlevel.com/v2/location/{location_id}/contacts/detail/{client_record.go_high_level_id}"
            }
        })

    if getattr(client_record, "cancel_tag", False):
        components.append({
            "type": "text",
            "id": "cancellation_status",
            "text": "🚫 Patient is Cancelled",
            "style": "header",
            "align": "center",
        })
    return components

@canvas_routes.route("/initialize", methods=["POST"])
@intercom_signature_required
def initialize(message = None, status = False):
    body = request.get_json() or {}
    client_record_id = body.get("contact", {}).get("custom_attributes", {}).get("PB ID", '')

    if (not client_record_id) and (not status):
        email = body.get("contact", {}).get("email", "")
        components = [
            {
                "type": "text",
                "id": "missing_pb_id_text",
                "text": "⚠️ No PB ID found. Please enter one to continue.",
                "style": "header",
                "align": "center"
            },
            {
                "type": "input",
                "id": "manual_client_record_id",
                "label": "Enter PB ID",
                "placeholder": "e.g., 6662b77639380a84857ab759"
            },
            {
                "type": "button",
                "id": "submit_pb_id",
                "label": "Submit PB ID",
                "style": "primary",
                "action": {"type": "submit"},
            }
        ]
        if email:
            fronted_url = "https://admin.zappyhealth.com" if Config.is_production() else "http://localhost:3000"
            setup_link = {
                "type": "button",
                "id": "set_up_link",
                "label": "Follow Link To Setup PB ID",
                "style": "link",
                "action": {
                    "type": "url",
                    "url": f"{fronted_url}/customers?email={email}"
                }
            }
            components.insert(0, setup_link)
        return jsonify({"canvas": {"content": {"components": components}}}), 200

    components = [
        {
            "type": "text",
            "id": "header",
            "text": "Choose what data to view:",
            "style": "header",
            "align": "center",
        },
        {
            "type": "checkbox",
            "id": "dataChoice",
            "label": "",
            "options": [
                {"type": "option", "id": "orders", "text": "Orders"},
                {"type": "option", "id": "invoices", "text": "Invoices"},
                {"type": "option", "id": "ic_forms", "text": "IC Forms"},
                {"type": "option", "id": "sessions", "text": "Upcoming Sessions"},
                {"type": "option", "id": "monthly_questionnaires", "text": "Monthly Questionnaires"},
            ],
        },
        {
            "type": "button",
            "id": "submit_button",
            "label": "Submit",
            "style": "primary",
            "action": {"type": "submit"},
        },
    ]
    if message:
        message_info = {
            "type": "text",
            "id": "header",
            "text": message,
            "style": "header",
            "align": "center"
        }
        components.insert(0, message_info)
    if client_record_id:
        client_record = ClientRecord.query.get(client_record_id)
        if client_record:
            # components.extend(system_links(client_record))
            components = system_links(client_record, location_id) + components

        if client_record and not getattr(client_record, "is_verified", lambda: False)():
            last_sent = client_record.id_verification_reminder_sent_at
            verify_button = {
                "type": "button",
                "id": "verify_button",
                "label": "Verification Pending, Sent Verification Link",
                "style": "primary",
                "action": {"type": "submit"},
            }

            if last_sent:
                if last_sent.tzinfo is None:
                    last_sent = last_sent.replace(tzinfo=timezone.utc)
                now = datetime.now(timezone.utc)
                delta = now - last_sent
                if delta < timedelta(hours=24):
                    verify_button["label"] = "Verification Pending"
                    components.insert(1, {
                        "type": "text",
                        "id": "verify_info",
                        "text": f"📩 Link sent {humanize_timedelta(delta)}",
                        "style": "paragraph",
                        "align": "center"
                    })
            components.insert(0, verify_button)
    return jsonify({
        "canvas": {
            "content": {
                "components": components
            }
        }
    }), 200

@canvas_routes.route("/submit", methods=["POST"])
@intercom_signature_required
def handle_submit():
    body = request.get_json() or {}
    input_values = body.get("input_values", {})
    component_id = body.get("component_id")
    client_record_id = body.get("contact", {}).get("custom_attributes", {}).get("PB ID", '')
    # Handle navigation buttons first
    if component_id == "back_button":
        return initialize()
    if component_id == "switch_to_orders":
        return render_orders_canvas(client_record_id)
    if component_id == "switch_to_invoices":
        return render_invoices_canvas(client_record_id)
    if component_id == "switch_to_ic_forms":
        return render_ic_forms_canvas(client_record_id)
    if component_id == "switch_to_monthly_questionnaires":
        return render_monthly_questionnaires_canvas(client_record_id)
    if component_id == "switch_to_sessions":
        return render_sessions_canvas(client_record_id)
    if component_id == "verify_button":
        if client_record_id:
            client_record = ClientRecord.query.get(client_record_id)
            status = send_sms_and_email_for_identity_verification_link(client_record.id)
            if status:
                return initialize(message = "Verification Link Sent! ✅")
            else:
                return initialize(message = "Verification Link Failed! ❌")
        else:
            return initialize()
    if component_id == "submit_pb_id":
        pb_id = input_values.get("manual_client_record_id", None)
        client_record = ClientRecord.query.get(pb_id)
        if client_record:
            contact_id = body.get("contact", {}).get("id", "")
            data = {
              "custom_attributes": {
                "PB ID": client_record.id
              }
            }
            status = update_intercom_contact(contact_id, data)
            if status:
                client_record.intercom_id = contact_id
                db.session.commit()
                return initialize(message = "PB ID Updated Successfully! ✅", status = status)
            else:
                return initialize(message = "PB ID Update Failed! ❌", status = status)

    # Handle initial selection from checkbox
    choice = input_values.get("dataChoice", [])
    if not choice:
        return jsonify({
            "canvas": {"content": {"components": [
                {"type": "text", "text": "❌ Please select an option first", "style": "header"}
            ]}}
        }), 200

    if "orders" in choice:
        return render_orders_canvas(client_record_id)
    if "invoices" in choice:
        return render_invoices_canvas(client_record_id)
    if "ic_forms" in choice:
        return render_ic_forms_canvas(client_record_id)
    if "monthly_questionnaires" in choice:
        return render_monthly_questionnaires_canvas(client_record_id)
    if "sessions" in choice:
        return render_sessions_canvas(client_record_id)

    return jsonify({
        "canvas": {"content": {"components": [
            {"type": "text", "text": "⚠️ Unknown option selected"}
        ]}}
    }), 200


# ------------------------
# Sessions
# ------------------------
def render_sessions_canvas(client_record_id):
    sessions = (
        PbSession.query
        .filter(
            PbSession.client_record_id == client_record_id,
            PbSession.session_date >= date.today()   # only future or today
        )
        .order_by(PbSession.session_date.asc())     # soonest first
        .limit(5)
        .all()
    )
    components = [
        {"type": "text", "text": "*Upcoming 5 Sessions*", "style": "header"}
    ]
    if not sessions:
        components.append({"type": "text", "text": "No Upcoming Sessions found."})
    else:
        for o in sessions:
            components.append({
                "type": "text",
                "text": f"🔖 Session Date {o.session_date.strftime('%b %d, %Y')} | Status - {'Cancelled' if o.cancelled else 'Active'} | Service Type - {o.service_type.title()} | Created At {o.date_created.strftime('%b %d, %Y')}"
            })

    components.extend([
        {
            "type": "button",
            "id": "back_button",
            "label": "⬅ Back",
            "style": "secondary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_invoices",
            "label": "View Invoices",
            "style": "primary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_orders",
            "label": "View Orders",
            "style": "primary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_ic_forms",
            "label": "View IC Forms",
            "style": "primary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_monthly_questionnaires",
            "label": "View Monthly Questionnaires",
            "style": "primary",
            "action": {"type": "submit"}
        }
    ])
    return jsonify({"canvas": {"content": {"components": components}}}), 200

# ------------------------
# IC Forms View
# ------------------------
def render_monthly_questionnaires_canvas(client_record_id):
    forms = VirtualFollowUp.query.filter(VirtualFollowUp.client_record_id == client_record_id).order_by(VirtualFollowUp.created_at.desc()).limit(5).all()
    components = [
        {"type": "text", "text": "*Last 5 Monthly Forms*", "style": "header"}
    ]
    if not forms:
        components.append({"type": "text", "text": "No Monthly Forms found."})
    else:
        for o in forms:
            order_date_str = f"Order Date {o.order_date.strftime('%b %d, %Y')}" if o.order_date else "No Order Needed"
            components.append({
                "type": "text",
                "text": f"🔖 {o.status or 'N/A'} | {o.get_medication() or 'Unknown'} | {order_date_str} | {o.created_at.strftime('%b %d, %Y')}"
            })

    components.extend([
        {
            "type": "button",
            "id": "back_button",
            "label": "⬅ Back",
            "style": "secondary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_invoices",
            "label": "View Invoices",
            "style": "primary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_orders",   # unique id
            "label": "View Orders",
            "style": "primary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_ic_forms",
            "label": "View IC Forms",
            "style": "primary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_sessions",
            "label": "View Upcoming Sessions",
            "style": "primary",
            "action": {"type": "submit"}
        }
    ])
    return jsonify({"canvas": {"content": {"components": components}}}), 200


# ------------------------
# IC Forms View
# ------------------------
def render_ic_forms_canvas(client_record_id):
    forms = FormRequest.query.filter(FormRequest.client_record_id == client_record_id).order_by(FormRequest.created_at.desc()).limit(5).all()
    components = [
        {"type": "text", "text": "*Last 5 IC Forms*", "style": "header"}
    ]
    if not forms:
        components.append({"type": "text", "text": "No IC Forms found."})
    else:
        for o in forms:
            components.append({
                "type": "text",
                "text": f"🔖 {o.status or 'N/A'} | {o.medication or 'Unknown'} | {'Insurance' if o.insurance else 'Self-Pay'} | {o.created_at.strftime('%b %d, %Y')}"
            })

    components.extend([
        {
            "type": "button",
            "id": "back_button",
            "label": "⬅ Back",
            "style": "secondary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_invoices",
            "label": "View Invoices",
            "style": "primary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_orders",   # unique id
            "label": "View Orders",
            "style": "primary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_monthly_questionnaires",   # unique id
            "label": "View Monthly Questionnaires",
            "style": "primary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_sessions",
            "label": "View Upcoming Sessions",
            "style": "primary",
            "action": {"type": "submit"}
        }
    ])

    return jsonify({"canvas": {"content": {"components": components}}}), 200

# ------------------------
# Orders View
# ------------------------
def render_orders_canvas(client_record_id):
    orders = Order.query.filter(Order.client_record_id == client_record_id, Order.parent_order_id.is_(None), (Order.is_deleted.is_(False)) | (Order.is_deleted.is_(None))).order_by(Order.created_at.desc()).limit(5).all()
    components = [
        {"type": "text", "text": "*Last 5 Orders*", "style": "header"}
    ]

    if not orders:
        components.append({"type": "text", "text": "No orders found."})
    else:
        for o in orders:
            components.append({
                "type": "text",
                "text": f"📦 {o.medication or 'N/A'} | {o.status or 'Unknown'} | {o.created_at.strftime('%b %d, %Y')}"
            })

    # Add navigation buttons
    components.extend([
        {
            "type": "button",
            "id": "back_button",
            "label": "⬅ Back",
            "style": "secondary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_invoices",
            "label": "View Invoices",
            "style": "primary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_ic_forms",
            "label": "View IC Forms",
            "style": "primary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_monthly_questionnaires",   # unique id
            "label": "View Monthly Questionnaires",
            "style": "primary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_sessions",
            "label": "View Upcoming Sessions",
            "style": "primary",
            "action": {"type": "submit"}
        }
    ])

    return jsonify({"canvas": {"content": {"components": components}}}), 200


# ------------------------
# Invoices View
# ------------------------
def render_invoices_canvas(client_record_id):
    invoices = (PbInvoice.query.filter(PbInvoice.client_record_id == client_record_id).order_by(PbInvoice.created_at.desc())
                .limit(5).all())

    components = [
        {"type": "text", "text": "*Last 5 Invoices*", "style": "header"}
    ]

    if not invoices:
        components.append({"type": "text", "text": "No invoices found."})
    else:
        for inv in invoices:
            status = "Refunded" if inv.refunded else inv.status
            components.append({
                "type": "text",
                "text": f"🧾 Invoice #{inv.invoice_number} | {status.capitalize()} | {inv.created_at.strftime('%b %d, %Y')}"
            })

    # Add navigation buttons
    components.extend([
        {
            "type": "button",
            "id": "back_button",
            "label": "⬅ Back",
            "style": "secondary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_orders",   # unique id
            "label": "View Orders",
            "style": "primary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_ic_forms",
            "label": "View IC Forms",
            "style": "primary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_monthly_questionnaires",   # unique id
            "label": "View Monthly Questionnaires",
            "style": "primary",
            "action": {"type": "submit"}
        },
        {
            "type": "button",
            "id": "switch_to_sessions",
            "label": "View Upcoming Sessions",
            "style": "primary",
            "action": {"type": "submit"}
        }
    ])

    return jsonify({"canvas": {"content": {"components": components}}}), 200