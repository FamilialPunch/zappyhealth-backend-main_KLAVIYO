import time
from celery import shared_task
from config import Config
from datetime import datetime
from celery_singleton import Singleton
from app.services import (
    sync_orders_with_db,
    update_status_in_sheet,
    update_ic_details,
    create_package_and_payment_plan_from_sheet,
    update_ygt_insurance_sheet
)
from app.helpers.ups_tracking_helper import subscribe_order_on_ups
from app.models import FormRequest, PbInvoice
from app.database import db

@shared_task
def update_ygt_insurance_sheet_worker(pb_invoice_id, bind=True, base=Singleton):
    pb_invoice = PbInvoice.query.get(pb_invoice_id)
    form_request = pb_invoice.form_request
    current_datetime = datetime.now().strftime("%m/%d/%Y %H:%M")
    if form_request.form_id == "6463f6478b54b82d2bff1bae":
        data_dict = {'Invoice Paid Order': current_datetime}
        update_ygt_insurance_sheet(form_request.form_request_id, data_dict)


@shared_task
def update_status_in_sheet_job(tracking_number, ups_status, bind=True, base=Singleton):
    if Config.is_production():
        try:
            time.sleep(10)
            update_status_in_sheet(tracking_number, ups_status)
            print("Order status updated successfully in google sheet.")

        except Exception as e:
            print(f"Error updating order ups status in sheet: {e}")
            raise

@shared_task
def update_ic_sheet_worker(form_request_id, sheet_column_name, column_name, bind=True, base=Singleton):
    form_request = FormRequest.query.get(form_request_id)
    if form_request and column_name:
        setattr(form_request, column_name, True)
        db.session.commit()

    if Config.is_production() and form_request:
        try:
            time.sleep(10)
            update_ic_details(form_request.client_record_id, sheet_column_name)
            print("IC Update is completed")
        except Exception as e:
            print(f"Error Updating check sheet: {e}")
            raise


@shared_task
def create_package_and_payment_plan_from_sheet_job(sheet_name, sheet_tab):
    create_package_and_payment_plan_from_sheet("January cleanup", "Pts who need PP")
