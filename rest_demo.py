"""
REST Demo — sends IoT sensor data to Zerobus via HTTP POST + JSON.

Interface:  REST
Transport:  HTTP (stateless — new connection per request)
Format:     JSON
Best for:   Low-frequency devices, simple setup, no SDK needed

How it works:
1. Fetch an OAuth token from Databricks using the service principal credentials
2. POST a JSON array of records to the Zerobus REST endpoint
3. Receive HTTP 200 on success — data is now durable in the Delta table
4. Tokens expire every hour — this demo refreshes automatically

Run:
    python rest_demo.py
"""

import os
import time
import requests
from dotenv import load_dotenv
from simulate_iot import reading_stream

load_dotenv()

WORKSPACE_URL    = os.environ["DATABRICKS_WORKSPACE_URL"]
CLIENT_ID        = os.environ["DATABRICKS_CLIENT_ID"]
CLIENT_SECRET    = os.environ["DATABRICKS_CLIENT_SECRET"]
TARGET_TABLE     = os.environ["ZEROBUS_TARGET_TABLE"]
ZEROBUS_ENDPOINT = os.environ["ZEROBUS_SERVER_ENDPOINT"]

# Derive catalog, schema, table from fully qualified name
CATALOG, SCHEMA, TABLE = TARGET_TABLE.split(".")

REST_URL = f"{ZEROBUS_ENDPOINT}/zerobus/v1/tables/{TARGET_TABLE}/insert"

_token_cache = {"token": None, "expires_at": 0}


def get_oauth_token() -> str:
    """Fetch a Databricks OAuth token. Cached and auto-refreshed every hour."""
    if time.time() < _token_cache["expires_at"] - 60:
        return _token_cache["token"]

    print("  [auth] Fetching OAuth token...")
    authorization_details = [
        {"type": "unity_catalog_privileges", "privileges": ["USE CATALOG"],
         "object_type": "CATALOG", "object_full_path": CATALOG},
        {"type": "unity_catalog_privileges", "privileges": ["USE SCHEMA"],
         "object_type": "SCHEMA", "object_full_path": f"{CATALOG}.{SCHEMA}"},
        {"type": "unity_catalog_privileges", "privileges": ["SELECT", "MODIFY"],
         "object_type": "TABLE", "object_full_path": TARGET_TABLE},
    ]

    import json, urllib.parse
    resp = requests.post(
        f"{WORKSPACE_URL}/oidc/v1/token",
        auth=(CLIENT_ID, CLIENT_SECRET),
        data={
            "grant_type": "client_credentials",
            "scope": "all-apis",
            "authorization_details": json.dumps(authorization_details),
        },
    )
    resp.raise_for_status()
    data = resp.json()
    _token_cache["token"] = data["access_token"]
    _token_cache["expires_at"] = time.time() + data.get("expires_in", 3600)
    print("  [auth] Token acquired (valid ~1 hour)")
    return _token_cache["token"]


def send_batch(records: list[dict]) -> None:
    """POST a batch of records to the Zerobus REST endpoint."""
    token = get_oauth_token()
    resp = requests.post(
        REST_URL,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        },
        json=records,
    )
    resp.raise_for_status()


def main():
    print("=" * 55)
    print("  Zerobus Demo — REST Interface (HTTP + JSON)")
    print("=" * 55)
    print(f"  Target table : {TARGET_TABLE}")
    print(f"  Endpoint     : {REST_URL}")
    print()
    print("  Sending 10 IoT readings via HTTP POST...\n")

    for i, reading in enumerate(reading_stream(count=10, delay=0.3), start=1):
        send_batch([reading])
        print(f"  [{i:02d}] Sent → device={reading['device_id']:<12} "
              f"tag={reading['tag_name']:<12} "
              f"value={reading['value']:>8.4f} {reading['unit']}")

    print()
    print("  Done. Check your Delta table in Databricks (~5-30 sec to appear).")
    print(f"\n  SELECT * FROM {TARGET_TABLE} ORDER BY timestamp DESC LIMIT 10;")


if __name__ == "__main__":
    main()
