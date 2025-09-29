import http.client, json
from datetime import datetime
from app.models import ClientRecord
from app.helpers.api_log_helper import create_external_api_log


def notify_zappier_for_paid_invoice_helper(client_record_id, date):
    client_record = ClientRecord.query.get(client_record_id)

    payload = json.dumps(
        {
            "pb_client_id": client_record.id,
            "pb_client_email": client_record.email,
            "first_invoice_paid": True,
            "first_invoice_paid_date": date,
            "hooktype": "first_invoice_paid"
        }
    )
    try:
        conn = http.client.HTTPSConnection("hooks.zapier.com")
        headers = {"Content-Type": "application/json"}
        conn.request("POST", "/hooks/catch/9071522/2s0v0fu/", payload, headers)
        res = conn.getresponse()
        if res.status not in (200, 201, 202):
            print(
                f"Error in sending paid invoice zappier hook for client: {client_record_id}. Error code: {res.status} - {res.reason}"
            )
            return_response = False
        else:
            print(
                "Paid Invoice zappier hook sent succesfully for client:",
                client_record_id,
            )
            return_response = True

        data = res.read().decode("utf-8")
        data = json.loads(data) if data else None

        create_external_api_log(
            {
                "path": "hooks.zapier.com/hooks/catch/9071522/2s0v0fu/",
                "method": "POST",
                "request_data": json.loads(payload),
                "status": int(res.status),
                "response_data": data,
            }
        )
        return return_response
    except Exception as e:
        print(
            f"An error occurred in sending first invoice paid log for client {client_record_id}: {e}"
        )
        create_external_api_log(
            {
                "path": "hooks.zapier.com/hooks/catch/9071522/2s0v0fu/",
                "method": "POST",
                "request_data": json.loads(payload),
                "status": 500,
                "response_data": None,
            }
        )
        return False

def notify_zappier_invoice_payments_discontinued(client_record_id):
    client_record = ClientRecord.query.get(client_record_id)
    payload = json.dumps(
        {
            "pb_client_id": client_record.id,
            "pb_client_email": client_record.email,
            "invoice_payments_discontinued_date": datetime.utcnow().isoformat(),
            "hooktype": "invoice_payments_discontinued"
        }
    )

    try:
        conn = http.client.HTTPSConnection("hooks.zapier.com")
        headers = {"Content-Type": "application/json"}

        conn.request("POST", "/hooks/catch/9071522/2s0v0fu/", payload, headers)
        res = conn.getresponse()
        if res.status not in (200, 201, 202):
            print(
                f"Error in sending invoice payments discontinued zappier hook for client: {client_record_id}. Error code: {res.status} - {res.reason}"
            )
            return_response = False
        else:
            print(
                "invoice payments discontinued zappier hook sent succesfully for client:",
                client_record_id,
            )
            return_response = True

        data = res.read().decode("utf-8")
        data = json.loads(data) if data else None

        print("create webhook log")
        create_external_api_log(
            {
                "path": "hooks.zapier.com/hooks/catch/9071522/2s0v0fu/",
                "method": "POST",
                "request_data": json.loads(payload),
                "status": int(res.status),
                "response_data": data,
            }
        )

    except Exception as e:
        print(
            f"An error occurred in sending invoice payments discontinued log for client {client_record_id}: {e}"
        )
        create_external_api_log(
            {
                "path": "hooks.zapier.com/hooks/catch/9071522/2s0v0fu/",
                "method": "POST",
                "request_data": json.loads(payload),
                "status": 500,
                "response_data": None,
            }
        )
        print("create webhook log")
        return False