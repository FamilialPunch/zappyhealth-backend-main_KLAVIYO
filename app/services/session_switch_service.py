import json
import time
from datetime import datetime, timedelta

from app.models import PbSession, ClientRecord
from app.services.practice_better_service import headers_and_connection_for_platform

sessions = []
def get_tags(tag_ids):
    tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
    return [tag.to_dict()['name'] for tag in tags]
date = datetime.utcnow() - timedelta(days=1)
["66295e1ded079f216eb86df6", "64b06f8b0f476abd72f00c09", "6697c622a43221e6db7b8911", "64421e701e1676acd798901c", "674791dc7120aae374abc14e"]
user_ids = ['998c79da-6b95-4e19-a96e-4059a149270d', '98d6a867-38c8-421b-af73-8c8bcac8217d', '214a4895-2dda-4366-a3b8-656accbb8c71', '2be378ff-a759-44cf-8db3-a9b8397762d1', '415ea8e1-1198-4a48-b868-2a2f57c1e607']
# sessions = PbSession.query.filter(
#     PbSession.session_date > date,
#     # PbSession.user_id.in_(user_ids)
# ).all()


aa = []
for index, session in enumerate(sessions):
    print("INDEX: ", index)
    print(session.user.first_name)
    service_id = session.session_data.get('service', {}).get('id', '')
    aa.append(service_id)

date = datetime.utcnow()
lst = []
# sessions = PbSession.query.filter(PbSession.session_date > date).all()
for index, session in enumerate(sessions):
    print("INDEX: ", index)
    print(session.user.first_name)
    if session.session_data.get('service', {}).get('id', '') != "6675d6e4995de776aa266444":
        lst.append({"session_id": session.session_id,
                    "session_date": session.session_date,
                    "client_record_id":session.client_record.id})
            

count = 0
lst_retry = []
for session in lst:
    count+=1
    if count < 70:
        continue
    client_record_id = session.get("client_record_id")
    client_record = ClientRecord.query.get(client_record_id)
    names = get_tags(client_record.related_tags)
    if "Sts_cancelled" in names:
        print(f"Skipping Sts_cancelled account -- {client_record.first_name}")
        continue
    session_date = session.get("session_date")
    formatted_date = session_date.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    session_id = session.get("session_id")
    payload = {
        "id": session_id,
        "sessionDate": formatted_date,
        "serviceType": "virtual",
        "serviceId": "6675d6e4995de776aa266444",
        "transferToConsultantId": "66fee2c22c52762671f49fd0",
        "entityLinks": [
            {
                "type": "clientrecord",
                "id": client_record_id
            }
        ],
        "duration": 60
    }
    print(count)
    print(client_record_id)
    print(session_date)
    conn, headers = headers_and_connection_for_platform()
    conn.request("PUT", f"/api/consultant/sessions/{session_id}", json.dumps(payload), headers)
    res = conn.getresponse()
    if res.status == 200:
        time.sleep(1)
        print(res.read())
        print("Done for client record id: ", client_record_id)
    else:
        lst_retry.append({
            "client_record_id": client_record_id,
            "session_date": session_date,
            "session_id": session_id
        })
    print('-'*100)

count = 0
lst_retry = []
for session in lst:
    count+=1
    client_record_id = session.get("client_record_id")
    client_record = ClientRecord.query.get(client_record_id)
    names = get_tags(client_record.related_tags)
    if "Sts_cancelled" in names:
        print(f"Skipping Sts_cancelled account -- {client_record.first_name}")
        continue
    session_date = session.get("session_date")
    formatted_date = session_date.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    session_id = session.get("session_id")
    payload = {
        "id": session_id,
        "sessionDate": formatted_date,
        "serviceType": "virtual",
        "serviceId": "6675d6e4995de776aa266444",
        "entityLinks": [
            {
                "type": "clientrecord",
                "id": client_record_id
            }
        ],
        "duration": 60
    }
    print(count)
    print(client_record_id)
    print(session_date)
    conn, headers = headers_and_connection_for_platform()
    conn.request("PUT", f"/api/consultant/sessions/{session_id}", json.dumps(payload), headers)
    res = conn.getresponse()
    if res.status == 200:
        time.sleep(10)
        print(res.read())
        print("Done for client record id: ", client_record_id)
    else:
        lst_retry.append({
            "client_record_id": client_record_id,
            "session_date": session_date,
            "session_id": session_id
        })
    print('-'*100)
