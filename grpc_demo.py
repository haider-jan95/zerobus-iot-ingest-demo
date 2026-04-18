"""
gRPC Demo — sends IoT sensor data to Zerobus via gRPC + JSON (SDK).

Interface:  gRPC (via Zerobus Python SDK)
Transport:  HTTP/2 (persistent connection — stays open for the life of the stream)
Format:     JSON (Protobuf recommended for production — see README)
Best for:   High-throughput production workloads

How it works:
1. The SDK opens a persistent gRPC connection (stream) to Zerobus
2. Records are pushed through that open stream — no handshake per record
3. Each record gets an offset (receipt number)
4. wait_for_offset() blocks until the server confirms data is durable (~200ms P50)
5. stream.close() releases the connection

Key difference vs REST:
  REST  → new HTTP connection for every POST  (stateless, slower)
  gRPC  → one persistent HTTP/2 connection    (stateful, faster, lower overhead)

Run:
    python grpc_demo.py
"""

import os
from dotenv import load_dotenv
from zerobus.sdk.sync import ZerobusSdk
from zerobus.sdk.shared import RecordType, StreamConfigurationOptions, TableProperties
from simulate_iot import reading_stream

load_dotenv()

WORKSPACE_URL    = os.environ["DATABRICKS_WORKSPACE_URL"]
ZEROBUS_ENDPOINT = os.environ["ZEROBUS_SERVER_ENDPOINT"]
CLIENT_ID        = os.environ["DATABRICKS_CLIENT_ID"]
CLIENT_SECRET    = os.environ["DATABRICKS_CLIENT_SECRET"]
TARGET_TABLE     = os.environ["ZEROBUS_TARGET_TABLE"]


def main():
    print("=" * 55)
    print("  Zerobus Demo — gRPC Interface (HTTP/2 + JSON SDK)")
    print("=" * 55)
    print(f"  Target table : {TARGET_TABLE}")
    print(f"  Endpoint     : {ZEROBUS_ENDPOINT}")
    print()

    # Step 1: Create the SDK client (no connection yet)
    sdk = ZerobusSdk(ZEROBUS_ENDPOINT, WORKSPACE_URL)

    # Step 2: Open a persistent gRPC stream to the target table
    print("  Opening gRPC stream...")
    stream = sdk.create_stream(
        CLIENT_ID,
        CLIENT_SECRET,
        TableProperties(TARGET_TABLE),
        StreamConfigurationOptions(record_type=RecordType.JSON),
    )
    print("  Stream open. Sending 10 IoT readings...\n")

    try:
        last_offset = None

        for i, reading in enumerate(reading_stream(count=10, delay=0.2), start=1):
            # Step 3: Push record through the open stream, get back an offset
            last_offset = stream.ingest_record_offset(reading)
            print(f"  [{i:02d}] Sent → device={reading['device_id']:<12} "
                  f"tag={reading['tag_name']:<12} "
                  f"value={reading['value']:>8.4f} {reading['unit']:<6} "
                  f"offset={last_offset}")

        # Step 4: Wait for durability confirmation on the last offset
        # This confirms ALL records up to last_offset are durably stored
        print(f"\n  Waiting for durability confirmation (offset {last_offset})...")
        stream.wait_for_offset(last_offset)
        print("  Confirmed durable. Data will appear in Delta table within ~5-30 sec.")

    finally:
        # Step 5: Always close the stream to release the gRPC connection
        stream.close()
        print("  Stream closed.")

    print(f"\n  SELECT * FROM {TARGET_TABLE} ORDER BY timestamp DESC LIMIT 10;")


if __name__ == "__main__":
    main()
