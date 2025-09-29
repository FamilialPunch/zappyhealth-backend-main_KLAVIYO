import os
import json
import base64
import random
import string
import urllib.parse
from datetime import datetime
from config import settings
import http.client
from dotenv import load_dotenv

load_dotenv()
ups_client_id = os.getenv("UPS_CLIENT_ID")
ups_client_secret = os.getenv("UPS_CLIENT_SECRET")
ups_redirect_uri = os.getenv("UPS_REDIRECT_URI")
ups_auth_uri = os.getenv("UPS_AUTH_URL")
root_url = os.getenv("ROOT_URL")

def get_ups_access_token():
    ups_creds = settings.REDIS_CLIENT.get("UPS_TOKENS")
    access_token = json.loads(ups_creds)['access_token']
    refresh_token = json.loads(ups_creds)['refresh_token']
    return access_token, refresh_token

def connection_and_base64_token():
    conn = http.client.HTTPSConnection(ups_auth_uri)
    credentials = f'{ups_client_id}:{ups_client_secret}'
    base_64_token = base64.b64encode(credentials.encode('utf-8')).decode('utf-8')
    return conn, base_64_token

def ups_auth_url():
    return f"{ups_auth_uri}/security/v1/oauth/authorize?client_id={ups_client_id}&redirect_uri={ups_redirect_uri}&response_type=code"

def create_ups_access_token(code):
    conn, base_64_token = connection_and_base64_token()
    payload = f"grant_type=authorization_code&code={code}&redirect_uri={ups_redirect_uri}"
    headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Authorization': f"Basic {base_64_token}",
    }
    conn.request("POST", "/security/v1/oauth/token", payload, headers)
    res = conn.getresponse()
    if res.code == 200:
        token_data = res.read().decode("utf-8")
        print(token_data)
        settings.REDIS_CLIENT.set("UPS_TOKENS", token_data)
        print("UPS TOKEN FETCHED SUCESSFULLY")

def refresh_ups_token():
    conn, base_64_token = connection_and_base64_token()
    access_token, refresh_token = get_ups_access_token()
    payload = f"grant_type=refresh_token&refresh_token={refresh_token}"
    headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Authorization': f"Basic {base_64_token}",
    }
    conn.request("POST", "/security/v1/oauth/refresh", payload, headers)
    res = conn.getresponse()
    if res.code == 200:
        token_data = res.read().decode("utf-8")
        settings.REDIS_CLIENT.set("UPS_TOKENS", token_data)
        print("UPS TOKEN REFRESHED SUCESSFULLY")

def random_string_api():
    current_datetime = datetime.utcnow()
    datetime_str = current_datetime.strftime('%Y%m%d%H%M%S')
    random_string = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
    transaction_src = f"{datetime_str}{random_string}"
    return random_string, transaction_src

def fetch_tracking_details(inquiry_number):
    random_string, transaction_src = random_string_api()
    conn, base_64_token = connection_and_base64_token()
    access_token, refresh_token = get_ups_access_token()
    query = {
        "locale": "en_US",
        "returnSignature": "false",
        "returnMilestones": "false",
        "returnPOD": "false"
    }
    query_string = urllib.parse.urlencode(query)
    headers = {
        "Authorization": f"Bearer {access_token}",
        "transId": random_string,
        "transactionSrc": transaction_src
    }
    conn.request("GET", f"/api/track/v1/details/{inquiry_number}", headers=headers)
    res = conn.getresponse()
    if res.status == 200:
        data = res.read().decode("utf-8")
        data = json.loads(data)
        print(data)
        return data
    else:
        print(f"Request failed with status code {res.status}")
        print(res.read().decode("utf-8"))
        return None
    conn.close()

def subcribe_tracking_numbers_for_alert(tracking_numbers):
    print(tracking_numbers)

    random_string, transaction_src = random_string_api()
    conn, base_64_token = connection_and_base64_token()
    access_token, refresh_token = get_ups_access_token()
    payload = json.dumps({
      "locale": "en_US",
      "countryCode": "US",
      "trackingNumberList": tracking_numbers,
      "eventPreference": [
        "string"
      ],
      "destination": {
        "url": f"{root_url}/ups/ups_tracking_alert",
        "credentialType": "Bearer",
        "credential": "string"
      }
    })
    headers = {
      'Authorization': f"Bearer {access_token}",
      'Content-Type': 'application/json',
      'transId': random_string,
      'transactionSrc': transaction_src,
    }
    print(payload)
    conn.request("POST", "/api/track/v1/subscription/standard/package", payload, headers)
    res = conn.getresponse()
    if res.code == 200:
        data = res.read()
        print(data)
        print("Subscribed sucessfully for UPS tracking for next 14 days.")
    print(data.decode("utf-8"))