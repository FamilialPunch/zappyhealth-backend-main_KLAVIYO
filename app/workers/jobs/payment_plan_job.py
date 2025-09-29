from app.services import *
from sqlalchemy.sql import func, cast
from sqlalchemy import DateTime, Integer
from datetime import datetime
from celery import shared_task
from app.database import db
import time

december_start = datetime(2024, 10, 1)
december_end = datetime(2024, 12, 31, 23, 59, 59)

CONSULTANTS = ['64421e701e1676acd798901c', '66fee2c22c52762671f49fd0', '674791dc7120aae374abc14e', '660ad1d9487436bb5f093339', '646befe84a41851d561a26dd', '65d8d21d2c4eb14dba84394c', '6511b1ce02241ba5e276ba40', '65bbbfc74107acdb0230ec8c', '651c4a0e046974aa7ff9ad3b', '65709939d82af5df0c800829', '65b2ef0d9e75a90a6c6c2284', '6511aa211b6bb14f12bd8ee8', '64496cf85634e620f6865ad4', '661d60998a3242a8e019d107', '64b06f8b0f476abd72f00c09', '66467f1af658331070438569', '664cd6c09767f9cb1e8adcc2', '66295e1ded079f216eb86df6', '6697c622a43221e6db7b8911', '658dc172271af76eaca70b8b', '6647e1875b7377e70ad5f169', '65b3023dde2a54691ea5ce26', '66aa50fd57405c7b75b032df', '6601c1b3f578000a92f1e2f8']

@shared_task
def run_pp_delete_job():
    paid_invoices = (
        db.session.query(
            PbInvoice.client_record_id,
            func.count(PbInvoice.id).label('invoice_count'),
            func.array_agg(PbInvoice.pb_invoice_id).label('invoice_ids')
        )
        .filter(
            PbInvoice.status == 'paid',
            cast(
                PbInvoice.pb_invoice_metadata['paymentHistory'][0]['paymentDate'].astext, DateTime
            ).between(december_start, december_end),
            PbInvoice.pb_invoice_metadata['total']['amount'].astext.cast(Integer) > 35000
        )
        .group_by(PbInvoice.client_record_id)
        .having(func.count(PbInvoice.id) > 0)
        .all()
    )
    total = len(paid_invoices)
    count = 0
    for invoice in paid_invoices:
        client_record_id = invoice[0]
        paid_invoices_count = invoice[1]
        pb_invoice_ids = invoice[2]
        count = count + 1
        print(f"Done with --> {count} out of {total}")
        for consultant_id in CONSULTANTS:
            print(f"CONSULTANT ID --> {consultant_id}")
            print(f"CLIENT RECORD ID --> {client_record_id}")
            pps = get_pps(consultant_id, client_record_id)
            time.sleep(5)
            print(pps)
            if pps:
                for pp in pps:
                    paymentplan_id = pp.get('id')
                    delete_pp(paymentplan_id)
                    time.sleep(5)
                break
        print("-" * 100)


def get_pps(consultant_id, client_record_id):
    conn, headers = headers_and_connection_for_platform()
    conn.request("GET", f"/api/consultant/automations?as_consultant={consultant_id}&limit=20&links=clientrecord:{client_record_id}&sort=date_desc&types=recurringpaymentautomation", "", headers)
    res = conn.getresponse()
    if res.status == 200:
        data = res.read().decode("utf-8")
        print(data)
        data = json.loads(data)
        return data['items']
    else:
        print(f"Failed to get payment plans. Status: {res.status}")
        return False


def get_payment_plans_without_consultant(client_record_id):
    conn, headers = headers_and_connection_for_platform()
    conn.request(
        "GET",
        f"/api/consultant/automations?links=clientrecord:{client_record_id}&sort=date_desc&types=recurringpaymentautomation",
        "",
        headers,
    )
    res = conn.getresponse()
    if res.status == 200:
        data = res.read().decode("utf-8")
        data = json.loads(data)
        return data["items"]
    else:
        print(f"Failed to get payment plans. Status: {res.status}")
        return False


def delete_pp(paymentplan_id):
    try:
        conn, headers = headers_and_connection_for_platform()
        conn.request("DELETE", f"/api/consultant/automations/{paymentplan_id}", None, headers)
        res = conn.getresponse()
        if res.status == 200:
            print("Deleted Payment Plan")
        else:
            print(f"Failed to delete payment plan. Status: {res.status}")
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        conn.close()
