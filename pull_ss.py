import os
import json
import csv
import requests
import pandas as pd
from time import sleep
from authlib.integrations.requests_client import OAuth1Auth
from authlib.oauth1.rfc5849.client_auth import ClientAuth
from authlib.oauth1.rfc5849.signature import generate_signature_base_string
from oauthlib.oauth1.rfc5849.signature import sign_hmac_sha256


class NetsuiteClient:
    def __init__(self, consumer_key, consumer_secret, token_id, token_secret, account_id):
        self.consumer_key = consumer_key
        self.consumer_secret = consumer_secret
        self.token_id = token_id
        self.token_secret = token_secret
        self.account = account_id
        self.oauth_signature_method = "HMAC-SHA256"
        self.restlet_api_root = f"https://{account_id}.restlets.api.netsuite.com"
        self.setup_session()

    def authlib_hmac_sha256_sign_method(self, client, request):
        base_string = generate_signature_base_string(request)
        return sign_hmac_sha256(base_string, client.client_secret, client.token_secret)

    def setup_session(self):
        ClientAuth.register_signature_method(
            "HMAC-SHA256", self.authlib_hmac_sha256_sign_method
        )

        auth = OAuth1Auth(
            client_id=self.consumer_key,
            client_secret=self.consumer_secret,
            token=self.token_id,
            token_secret=self.token_secret,
            realm=self.account,
            signature_method=self.oauth_signature_method,
        )

        self.session = requests.Session()
        self.session.auth = auth

    def hit_api(self, url, method, params=None, data=None, headers=None):
        if headers is None:
            headers = {"Content-Type": "application/json", "Accept": "application/json"}

        try:
            response = self.session.request(
                method=method, url=url, json=data, params=params, headers=headers
            )

            if response.status_code == 429:
                print("Rate limited. Waiting 10 seconds before retrying...")
                sleep(10)
                return self.hit_api(url, method, params, data, headers)

            try:
                result = response.json()
            except json.JSONDecodeError:
                result = {"content": response.text}

            if response.status_code != 200:
                result = {"error": result, "status_code": response.status_code}

            return result

        except requests.exceptions.RequestException as e:
            return {"error": str(e), "status_code": 500}

    def fetch_saved_search(self, script_id, deploy_id, search_id, result_type="object", search_type=None):
        url = f"{self.restlet_api_root}/app/site/hosting/restlet.nl"
        params = {
            "script": script_id,
            "deploy": deploy_id,
            "search_id": search_id,
            "result": result_type
        }
        if search_type:
            params["search_type"] = search_type

        return self.hit_api(url, "GET", params=params)


def json_to_dataframe(json_data):
    """
    Convert the NetSuite JSON result into a flattened pandas DataFrame.
    """
    if isinstance(json_data, dict) and "data" in json_data:
        records = json_data["data"]
    elif isinstance(json_data, list):
        records = json_data
    else:
        return pd.DataFrame()

    flattened_rows = []
    for record in records:
        flat = {}
        for key, value in record.items():
            if isinstance(value, list) and value and isinstance(value[0], dict):
                flat[f"{key}_value"] = "|".join(str(v.get("value", "")) for v in value)
                flat[f"{key}_text"] = "|".join(str(v.get("text", "")) for v in value)
            elif isinstance(value, dict):
                flat[f"{key}_value"] = value.get("value", "")
                flat[f"{key}_text"] = value.get("text", "")
            else:
                flat[key] = value
        flattened_rows.append(flat)

    return pd.DataFrame(flattened_rows)


# -----------------------------
# UPDATED MAIN FUNCTION
# -----------------------------
def main(search_id, search_type):
    CONSUMER_KEY = os.environ.get("NETSUITE_CONSUMER_KEY")
    CONSUMER_SECRET = os.environ.get("NETSUITE_CONSUMER_SECRET")
    TOKEN_ID = os.environ.get("NETSUITE_TOKEN_ID")
    TOKEN_SECRET = os.environ.get("NETSUITE_TOKEN_SECRET")
    ACCOUNT_ID = os.environ.get("NETSUITE_ACCOUNT_ID")

    SCRIPT_ID = '3078'
    DEPLOY_ID = '1'
    RESULT_TYPE = 'object'
    SEARCH_TYPE = search_type

    client = NetsuiteClient(
        consumer_key=CONSUMER_KEY,
        consumer_secret=CONSUMER_SECRET,
        token_id=TOKEN_ID,
        token_secret=TOKEN_SECRET,
        account_id=ACCOUNT_ID
    )

    result = client.fetch_saved_search(
        script_id=SCRIPT_ID,
        deploy_id=DEPLOY_ID,
        search_id=search_id,
        result_type=RESULT_TYPE,
        search_type=SEARCH_TYPE
    )

    if "error" in result:
        print(result)
        return pd.DataFrame()

    df = json_to_dataframe(result)

    csv_filename = f"search_{search_id}.csv"
    df.to_csv(csv_filename, index=False, encoding="utf-8-sig")
    print(f"CSV saved: {csv_filename}")


    return df

