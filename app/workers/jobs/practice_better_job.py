import os
import http.client
import json
from urllib.parse import quote_plus
from dotenv import load_dotenv
from celery import shared_task
from datetime import datetime
from config import settings, Config
from app.models.tag import find_or_create_client_tag, db
from app.models.client_record import find_or_create_client_record
from app.models import User, PbInvoice, ClientRecord, Tag
from app.helpers.api_log_helper import create_external_api_log
from app.services import *
from app.helpers.external_api_helper import notify_zappier_invoice_payments_discontinued, notify_zappier_for_paid_invoice_helper
from app.helpers.practice_better_helper import *
import time
from sqlalchemy import desc

load_dotenv()
client_id = os.environ['PRACTICE_BETTER_CLIENT_ID']
client_secret = os.environ['PRACTICE_BETTER_CLIENT_SECRET']
API_ENDPOINT = os.environ['PRACTICE_BETTER_URL']


def check_env():
    return Config.is_production()

@shared_task
def refresh_pb_token():
    if check_env():
        try:
            refresh_practice_better_auth_token()
        except Exception as e:
            print(f"Error refeshing pb token: {e}")
            raise

@shared_task
def associate_ic_invoice_job():
    """
    Validate the inovice then associate with IC
    """
    if check_env():
        try:
            pass
            # sync_ic_invoices()
            # associate_ic_invoice()
        except Exception as e:
            print(f"Error syncing form requests: {e}")
            raise

@shared_task
def invoice_automation():
    if check_env():
        try:
            pb_invoices = PbInvoice.query.filter(
                PbInvoice.status == 'paid',
                PbInvoice.form_request_id.isnot(None),
                PbInvoice.ic_status==False
            ).all()
            for pb_invoice in pb_invoices:
                if pb_invoice.form_request.status == "Reviewed":
                        print("Make invoice")
                        create_package_and_payment_plan(pb_invoice.id)
        except Exception as e:
            print(f"Error in invoice automation: {e}")
            raise

@shared_task
def sync_pb_tasks_job():
    if Config.is_production():
        try:
            users = User.query.all()
            for user in users:
                if user.pb_consultant_id:
                    get_pb_tasks(user.pb_consultant_id)
                else:
                    print("No PB Consultant is found for user on Practice Better.")
            print("PbTasks synchronized successfully.")
        except Exception as e:
            print(f"Error syncing pb tasks: {e}")
            raise

@shared_task
def save_clients_to_db():
    """
    Save client records to the database if the application is in production.
    """
    if check_env():
        try:
            sync_client_records()
            sync_pb_tasks_job()
            update_all_cancel_tags()
            print("Client records and tasks synchronized successfully.")
        except Exception as e:
            print(f"Error syncing client records: {e}")
            raise

def update_all_cancel_tags():
    tags = Tag.query.all()
    tag_map = {tag.id: tag.to_dict()['name'].lower() for tag in tags}
    client_records = ClientRecord.query.all()
    for index, client_record in enumerate(client_records):
        print(f"INDEX --> {index}")
        names = [tag_map.get(tag_id, "").lower() for tag_id in (client_record.related_tags or [])]
        client_record.cancel_tag = any(
            name in {"cancelled_client", "sts_cancelled"} for name in names
        )
    db.session.commit()

@shared_task
def save_invoices_to_db():
    """
    Save pb invoices to the database if the application is in production.
    """
    if check_env():
        try:
            sync_invoices()
            print("PbInvoices synchronized successfully.")
        except Exception as e:
            print(f"Error syncing client records: {e}")
            raise

@shared_task
def patch_sessions():
    count = 1
    aa = PbSession.query.all()
    print(f"Total Sessions --> {len(aa)}")
    for a in aa:
        count = count + 1
        print(f"Updated sessions --> {count}")
        a.session_type = a.session_data.get('service', {}).get('name')
        db.session.commit()

@shared_task
def save_form_requests_to_db(sync_form_id = None):
    """
    Save form requests to the database if the application is in production.
    """
    if check_env():
        try:
            sync_invoices()
            sync_form_requests(sync_form_id)
            associate_invoice()
            print("Form requests synchronized successfully.")
        except Exception as e:
            print(f"Error syncing form requests: {e}")
            raise

@shared_task
def save_pb_client_packages_to_db():
    """
    Save pb_client_packages data to the database if the application is in production.
    """
    if check_env():
        try:
            # sync_pb_client_packages()
            print("PbClientPackages synchronized successfully.")
        except Exception as e:
            print(f"Error syncing sessions: {e}")
            raise

@shared_task
def check_deleted_and_cancelled_sessions():
    sessions = (
        PbSession.query
        .filter(PbSession.session_date > datetime.utcnow(), PbSession.cancelled == False)
        .order_by(PbSession.session_date.asc())
        .all()
    )
    count = 0
    for index, session in enumerate(sessions, start=1):
        status, data = get_session(session.session_id)
        print(f"INDEX --> {index} -- {status}")
        print(f"https://my.practicebetter.io/#/p/clients/{session.client_record_id}/sessions/{session.session_id}")
        if status == "not_found":
            count += 1
            session.cancelled = True
        elif status == "error":
            print(f"Skipped session {session.session_id} due to API error")
        if index % 1000 == 0:
            db.session.commit()
            print(f"Committed {index} records so far...")
            print("Pausing for 10 seconds to avoid rate limits...")
            time.sleep(10)
    db.session.commit()
    print(f"Final commit done. Total cancelled sessions: {count}")

@shared_task
def save_sessions_to_db():
    """
    Save session data to the database if the application is in production.
    """
    if check_env():
        try:
            sync_sessions()
            print("Sessions synchronized successfully.")
        except Exception as e:
            print(f"Error syncing sessions: {e}")
            raise

@shared_task
def sync_client_form_requests_job(client_record_id):
    if check_env():
        try:
            sync_client_form_requests(client_record_id)
            sync_sessions_for_client(client_record_id)
            sync_form_requests_vf_for_client(client_record_id)
            print("Sync client forms from webhook trigger.")
        except Exception as e:
            print(f"Error syncing sessions: {e}")
            raise

@shared_task
def get_tags():
    page_number = 0
    if check_env():
        try:
            has_more = True
            while has_more:
                tags, has_more = get_client_tags(page_number)
                for tag in tags:
                    find_or_create_client_tag(tag)
                page_number += 1
        except Exception as e:
            print(f"An error occurred: {e}")
            raise

@shared_task
def notify_zappier_for_paid_invoice(client_record_id, invoice_id):
    if check_env():
        pb_invoice = PbInvoice.query.get(invoice_id)
        date, amount, invoice_created = get_paid_invoice_date_amount(pb_invoice.pb_invoice_metadata)
        if date and client_record_id:
            notify_zappier_for_paid_invoice_helper(client_record_id, date)

@shared_task
def update_client_tag(client_id, tag_id, action="add"):
    if check_env():
        try:
            if isinstance(tag_id, str):
                tag_ids = [tag_id]
            elif isinstance(tag_id, (list, tuple)):
                tag_ids = tag_id
            else:
                raise TypeError("tag_id must be a string or an array of strings")

            conn, headers = headers_and_connection_for_platform()
            payload = json.dumps({
                "id": get_client_id_as_per_env(client_id),
                "object": "clientrecord",
                "actions": [{
                    "actionType": action,
                    "tagIds": tag_ids,
                    "tags": [{"id": tag_id_item} for tag_id_item in tag_ids]
                }]
            })
            conn.request("PUT", "/api/consultant/taggables", payload, headers)
            res = conn.getresponse()

            if res.status == 200:
                return True
            else:
                print(res.read())
                return False
        except Exception as e:
            print(f"Error updating client tag for client {client_id}: {str(e)}")
            return False


def cancel_client_packages(package_id):
    if check_env():
        try:
            conn, headers = headers_and_connection_for_platform()
            payload = json.dumps(
                {
                "cancelPendingBookings": True,
                "cancelRecurringAutomations": True
                }
            )
            conn.request("POST",f"/api/consultant/packages/instances/{package_id}/cancel",payload,headers,)
            res = conn.getresponse()
            if res.status != 202:
                raise Exception(
                    f"Error in cancelling client packages API: {res.code} {res.reason}"
                )
            else:
                return f"Client Package ({package_id}) is cancelled!"

        except Exception as e:
            print(f"Error in cancelling client packages {package_id}: {e}")
            return False


@shared_task
def retreive_and_cancel_client_packages(client_id):
    if check_env():
        try:
            client_id = get_client_id_as_per_env(client_id)
            conn, headers = headers_and_connection()
            status="['pending', 'confirmed']"
            encoded_status = quote_plus(status)
            conn.request("GET",f"/consultant/packages/instances?records={client_id}&expired=false&status={encoded_status}","",headers,)
            res = conn.getresponse()
            if res.status != 200:
                raise Exception(
                    f"Error in retreiveng client packages for client {client_id}: {res.code} {res.reason}"
                )
            packages_object = json.loads(res.read().decode("utf-8"))
            packages = packages_object.get("items")
            if packages:
                for package in packages:
                    if package["cancellable"]:
                        cancel_client_packages(package["id"])
                        time.sleep(5)
            notify_zappier_invoice_payments_discontinued(client_record_id=client_id)

            # Unenroll client from GLP program
            glp_program_id = '65efa89637180b29c2aab45e'
            unenroll_client_from_program(glp_program_id, client_id)

            # Unenroll client from Community chat program
            community_chat_program_id = "65cfe6ee7703b323d4857683"
            unenroll_client_from_program(community_chat_program_id, client_id)

            # Unenroll client from Community chat program
            how_to_and_faq_program_id = "65d62e3a44603e17fa671bd4"
            unenroll_client_from_program(how_to_and_faq_program_id, client_id)

            # Unenroll client from Community chat program
            GLP1_consultation_online_program_id = "664f7babf75d8b205f6ec529"
            unenroll_client_from_program(GLP1_consultation_online_program_id, client_id)

            # Delete pending form requests
            form_requests = FormRequest.query.filter_by(client_record_id=client_id, completed=False).all()
            virtual_follow_ups = VirtualFollowUp.query.filter_by(client_record_id=client_id, completed=False).all()
            all_requests =  form_requests + virtual_follow_ups
            for form in all_requests:
                if delete_form_request(form.form_request_id):
                    print("Deleted from PB")
                    db.session.delete(form)
                    db.session.commit()
                    print("Deleted from admin")
                else:
                    print("Might be some issue")
        except Exception as e:
            print(f"Error in cancelling client ({client_id}) package: {e}")
            return False

def cancel_client_sessions(session_id):
    if check_env():
        try:
            conn, headers = headers_and_connection_for_platform()
            conn.request("POST",f"/api/consultant/sessions/{session_id}/cancel", json.dumps({"notify": False}), headers)
            res = conn.getresponse()
            if res.status != 202:
                raise Exception(
                    f"Error in cancelling client session API: {res.code} {res.reason}"
                )
            else:
                return f"Client session ({session_id}) is cancelled!"

        except Exception as e:
            print(f"Error in cancelling client session {session_id}: {e}")
            return False


@shared_task
def retreive_and_cancel_client_sessions(client_id):
    if check_env():
        try:
            conn, headers = headers_and_connection()
            conn.request(
                "GET",
                f"/consultant/sessions?records={client_id}",
                "",
                headers,
            )
            res = conn.getresponse()

            if res.status != 200:
                raise Exception(
                    f"Error in retreiveng client packages for client {client_id}: {res.code} {res.reason}"
                )

            data_string = res.read()
            sessions_object = json.loads(data_string.decode("utf-8"))
            sessions = sessions_object.get("items")
            if sessions:
                for session in sessions:
                    if session["cancellable"]:
                        cancel_client_sessions(session["id"])
                        time.sleep(5)

        except Exception as e:
            print(f"Error in cancelling client ({client_id}) package: {e}")
            return False


@shared_task
def unenroll_cancelled_clients_from_GLP():
    try:
        cancelled_tag = Tag.query.filter_by(name="Sts_cancelled").first()
        cancelled_clients = (
            db.session.query(ClientRecord)
            .filter(ClientRecord.related_tags.any(cancelled_tag.id))
            .all()
        )
        glp_program_id = "65efa89637180b29c2aab45e"

        for client in cancelled_clients:
            response = unenroll_client_from_program(glp_program_id, client.id)
            if response:
                print(f"Client {client.email} unenrolled from program.")
            else:
                print(f"Error unenrolling client {client.email} from program.")

            time.sleep(4)

    except Exception as e:
        print(f"Error in unrolling client from GLP program: {e}")
        return False


@shared_task
def unenroll_cancelled_clients_from_community_chat_program():
    try:
        cancelled_tag = Tag.query.filter_by(name="Sts_cancelled").first()
        cancelled_clients = (
            db.session.query(ClientRecord)
            .filter(ClientRecord.related_tags.any(cancelled_tag.id))
            .all()
        )
        community_chat_program_id = "65cfe6ee7703b323d4857683"

        for client in cancelled_clients:
            response = unenroll_client_from_program(community_chat_program_id, client.id)
            if response:
                print(f"Client {client.email} unenrolled from program.")
            else:
                print(f"Error unenrolling client {client.email} from program.")

            time.sleep(4)

    except Exception as e:
        print(f"Error in unrolling client from Community chat program: {e}")
        return False


@shared_task
def retreive_and_cancel_payment_plans(client_record_id):
    from app.workers.jobs.payment_plan_job import (
        get_payment_plans_without_consultant,
        delete_pp,
    )

    client_record_id = get_client_id_as_per_env(client_record_id)
    payment_plans = get_payment_plans_without_consultant(client_record_id)
    time.sleep(2)
    if payment_plans:
        for payment_plan in payment_plans:
            paymentplan_id = payment_plan.get("id")
            delete_pp(paymentplan_id)
            time.sleep(2)

    print(f"Payment plans cancelled for client {client_record_id}.")


@shared_task
def cancel_payment_plans_sessions_and_unenroll_cancelled_clients_from_programs():
    if check_env():
        try:
            cancelled_tag = Tag.query.filter_by(name="Sts_cancelled").first()
            cancelled_clients = (
                db.session.query(ClientRecord)
                .filter(ClientRecord.related_tags.any(cancelled_tag.id))
                .order_by(desc(ClientRecord.date_created))
                .all()
            )
            how_to_and_faq_program_id = "65d62e3a44603e17fa671bd4"
            GLP1_consultation_online_program_id = "664f7babf75d8b205f6ec529"

            for current_client, client in enumerate(cancelled_clients, start=1):

                # Unenroll client from FAQ program
                time.sleep(2)

                faq_program_response = unenroll_client_from_program(
                    how_to_and_faq_program_id, client.id
                )
                if faq_program_response:
                    print(f"Client {client.email} unenrolled from FAQ program.")
                else:
                    print(f"Error unenrolling client {client.email} from FAQ program.")

                # Unenroll client from GLP1 online program
                time.sleep(2)

                glp1_program_response = unenroll_client_from_program(
                    GLP1_consultation_online_program_id, client.id
                )
                if glp1_program_response:
                    print(
                        f"Client {client.email} unenrolled from GLP1 consulation online program."
                    )
                else:
                    print(
                        f"Error unenrolling client {client.email} from GLP1 consulation online program."
                    )

                # Cancel Payment Plans of cnacelled clients
                time.sleep(2)
                retreive_and_cancel_payment_plans(client.id)

                # Cancel sessions of cancelled clients
                time.sleep(2)
                retreive_and_cancel_client_sessions(client.id)

                print(
                    f"------------------- Update: {current_client}/{len(cancelled_clients)} clients has been processed to unenroll form GLP1 online and FAQ program! -------------------"
                )

            print("Clients processed to unenroll from FAQ and GLP1 programs.")

        except Exception as e:
            print(f"Error in unrolling client from Community chat program: {e}")
            return False
