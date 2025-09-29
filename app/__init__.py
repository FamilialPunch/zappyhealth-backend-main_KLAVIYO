import os
import logging
from flask import Flask
from flask_cors import CORS
from flask_migrate import Migrate
from dotenv import load_dotenv
from flask_wtf.csrf import CSRFProtect
from .database import db
from app.workers.celery import celery_init_app
from rollbar_conf import init_rollbar

load_dotenv()

def create_app():
    app = Flask(__name__)
    app.config.from_object('config.Config')
    # allowed_origins = ["http://your-ngrok-subdomain.ngrok.io"]
    CORS(app)

    if __name__ != "__main__":
        gunicorn_logger = logging.getLogger('gunicorn.error')
        app.logger.handlers = gunicorn_logger.handlers
        app.logger.setLevel(gunicorn_logger.level)

    db.init_app(app)

    init_rollbar(app)
    celery_init_app(app)

    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')

    from app.controllers.chat_session.routes import session_routes
    from app.controllers.website_chatbot.routes import crisp_routes
    from app.controllers.admin.auth_controller import auth_routes
    from app.controllers.admin.orders_controller import order_routes
    from app.controllers.admin.clients_controller import client_routes
    from app.controllers.admin.intents_controller import intent_routes
    from app.controllers.admin.categories_controller import categories_routes
    from app.controllers.admin.knowledge_bases_controller import knowledge_base_routes
    from app.controllers.admin.knowledge_base_approvals_controller import knowledge_base_approval_routes
    from app.controllers.admin.check_ins_controller import check_in_routes
    from app.controllers.automation.order_controller import order_automation_routes
    from app.controllers.automation.check_ins_controller import check_in_automation_routes
    from app.controllers.automation.clients_controller import client_automation_routes
    from app.controllers.automation.forms_controller import client_form_automation_routes
    from app.controllers.admin.chatbot_controller import chat_session
    from app.controllers.admin.sms_logs_controller import sms_log_routes
    from app.controllers.admin.api_logs_controller import api_log_routes
    from app.controllers.admin.form_requests_controller import form_request_routes
    from app.controllers.admin.ai_prompts_controller import ai_prompt_routes
    from app.controllers.admin.email_logs_controller import email_log_routes
    from app.controllers.admin.users_controller import user_routes
    from app.controllers.admin.packages_controller import package_routes
    from app.controllers.admin.pb_invoices_controller import pb_invoice_routes
    from app.controllers.admin.pb_tasks_controller import pb_task_routes
    from app.controllers.admin.virtual_follow_ups_controller import virtual_follow_up_routes
    from app.controllers.admin.pb_client_packages_controller import pb_client_package_routes
    from app.controllers.ups.ups_alerts_controller import ups_tracking_routes
    from app.controllers.admin.pb_sessions_controller import pb_session_routes
    from app.controllers.webhooks.zapier_hooks_controller import zapier_hook_routes
    from app.controllers.webhooks.pharmacy_webhook_controller import pharmacy_webhook_routes
    from app.controllers.admin.reports.ic_reports_controller import ic_report_routes
    from app.controllers.admin.reports.vf_reports_controller import vf_report_routes
    from app.controllers.admin.discounts_controller import discount_routes
    from app.controllers.admin.documents_controller import  document_routes
    from app.controllers.automation.invoices_controller import invoice_routes
    from app.controllers.admin.blacklists_controller import blacklist_routes
    from app.controllers.webhooks.stripe_webhook_controller import stripe_webhook_routes
    from app.controllers.verify.verification_controller import verification_routes
    from app.controllers.admin.renewal_requests_controller import renewal_requests_routes
    from app.controllers.renewal_requests.renewal_request_controller import renewal_request_routes
    from app.controllers.intercom.intercom_controller import intercom_data_connecters_routes
    from app.controllers.intercom.canvas_controller import canvas_routes
    from app.controllers.admin.pharmacies_controller import pharmacy_routes
    from app.controllers.admin.tasks_controller import task_routes
    from app.controllers.patient_portal.patient_auth_controller import patient_auth_routes
    from app.controllers.klaviyo.klaviyo_controller import klaviyo_routes

    app.register_blueprint(session_routes)
    app.register_blueprint(crisp_routes)
    app.register_blueprint(knowledge_base_approval_routes)
    app.register_blueprint(knowledge_base_routes)
    app.register_blueprint(intent_routes)
    app.register_blueprint(auth_routes)
    app.register_blueprint(order_routes)
    app.register_blueprint(client_routes)
    app.register_blueprint(categories_routes)
    app.register_blueprint(check_in_routes)
    app.register_blueprint(order_automation_routes, url_prefix='/automation')
    app.register_blueprint(check_in_automation_routes, url_prefix='/automation')
    app.register_blueprint(client_automation_routes, url_prefix = '/automation')
    app.register_blueprint(client_form_automation_routes, url_prefix='/automation')
    app.register_blueprint(invoice_routes, url_prefix='/automation')
    app.register_blueprint(chat_session)
    app.register_blueprint(sms_log_routes)
    app.register_blueprint(api_log_routes)
    app.register_blueprint(form_request_routes)
    app.register_blueprint(ai_prompt_routes)
    app.register_blueprint(email_log_routes)
    app.register_blueprint(user_routes)
    app.register_blueprint(package_routes)
    app.register_blueprint(pb_invoice_routes)
    app.register_blueprint(pb_task_routes)
    app.register_blueprint(virtual_follow_up_routes)
    app.register_blueprint(pb_client_package_routes)
    app.register_blueprint(ups_tracking_routes, url_prefix='/ups')
    app.register_blueprint(pb_session_routes)
    app.register_blueprint(zapier_hook_routes, url_prefix='/webhooks')
    app.register_blueprint(pharmacy_webhook_routes, url_prefix='/webhooks')
    app.register_blueprint(stripe_webhook_routes, url_prefix='/webhooks')
    app.register_blueprint(ic_report_routes, url_prefix='/reports')
    app.register_blueprint(vf_report_routes, url_prefix='/reports')
    app.register_blueprint(discount_routes)
    app.register_blueprint(document_routes)
    app.register_blueprint(blacklist_routes)
    app.register_blueprint(verification_routes)
    app.register_blueprint(renewal_requests_routes)
    app.register_blueprint(intercom_data_connecters_routes, url_prefix='/intercom')
    app.register_blueprint(canvas_routes, url_prefix='/intercom')
    app.register_blueprint(renewal_request_routes, url_prefix='/api/v1')
    app.register_blueprint(pharmacy_routes)
    app.register_blueprint(task_routes)
    app.register_blueprint(patient_auth_routes, url_prefix='/api/v1')
    app.register_blueprint(klaviyo_routes)

    migrate = Migrate(app, db)

    # with app.app_context():
    #     from .models import client_record

    return app
