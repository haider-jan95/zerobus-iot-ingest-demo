# Zerobus IoT Ingest Demo

A hands-on demo showing how to push IoT sensor data directly into Databricks Delta tables using the **Zerobus Ingest API** — no Kafka, no brokers, no streaming jobs.

---

## What This Demo Shows

```
Your IoT App
    │
    ├── REST (HTTP + JSON)   ──►  Zerobus REST Endpoint  ──►  Delta Table
    └── gRPC (HTTP/2 + Protobuf)  ──►  Zerobus gRPC Endpoint  ──►  Delta Table
```

Two interfaces, same Delta table, same result. This demo runs both so you can compare them side by side.

---

## The Core Concept

Traditional IoT → Databricks pipeline:
```
Sensors → Edge Platform → Kafka Broker → Kafka Topic → Streaming Job → Delta Table
                                   (3 hops, brokers to manage, always-on clusters)
```

Zerobus pipeline:
```
Sensors → Your App → Zerobus API → Delta Table
                    (1 hop, serverless, no brokers)
```

---

## Interfaces Explained

| Interface | Transport | Data Format | Best For |
|---|---|---|---|
| **REST** | HTTP/1.1 or HTTP/2 | JSON only | Low-frequency devices, simple setup |
| **gRPC** | HTTP/2 (persistent) | Protobuf or JSON | High-throughput, production workloads |
| **OTLP** | HTTP or gRPC | Protobuf | Environments already using OpenTelemetry |

> **Key insight**: REST and gRPC are both HTTP underneath. REST is a new connection per request. gRPC holds one persistent connection and streams data through it continuously.

---

## Project Structure

```
zerobus_iot_demo/
├── README.md
├── .env.example            # Copy to .env and fill in your credentials
├── setup.sql               # Create the target Delta table
├── rest_demo.py            # Send IoT data via REST (HTTP + JSON)
├── grpc_demo.py            # Send IoT data via gRPC (HTTP/2 + Protobuf/JSON)
├── simulate_iot.py         # Simulates a stream of IoT sensor readings
└── requirements.txt        # Python dependencies
```

---

## Setup

### 1. Prerequisites

- Python 3.9+
- A Databricks workspace with Unity Catalog enabled
- Zerobus Ingest available in your region

### 2. Create the Delta table

Run `setup.sql` in your Databricks SQL editor:

```sql
CREATE TABLE your_catalog.your_schema.iot_sensor_data (
    device_id   STRING,
    tag_name    STRING,
    value       DOUBLE,
    unit        STRING,
    timestamp   BIGINT
);
```

### 3. Create a Service Principal

In Databricks: **Settings → Identity and Access → Service Principals → Add**

Copy the **Client ID** (UUID) and generate a **Client Secret**. Then grant permissions:

```sql
GRANT USE CATALOG ON CATALOG <catalog> TO `<client-id>`;
GRANT USE SCHEMA ON SCHEMA <catalog.schema> TO `<client-id>`;
GRANT MODIFY, SELECT ON TABLE <catalog.schema.iot_sensor_data> TO `<client-id>`;
```

### 4. Configure credentials

```bash
cp .env.example .env
```

Fill in `.env` with your values.

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Running the Demo

### REST demo (HTTP + JSON)
```bash
python rest_demo.py
```

### gRPC demo (HTTP/2 + JSON via SDK)
```bash
python grpc_demo.py
```

### Simulated IoT stream (continuous)
```bash
python simulate_iot.py
```

---

## Why Not Connect Edge Platforms (e.g. Litmus Edge) Directly?

Zerobus only accepts data via:
1. **gRPC SDK** — requires your application to install and call the SDK
2. **REST API** — requires your application to make HTTP POST calls with OAuth token management
3. **OTLP** — requires OpenTelemetry instrumentation

Edge platforms like Litmus Edge use predefined, known service connectors (Kafka, AMQP, Azure Event Hubs, InfluxDB, etc.). They do not support:
- Generic HTTP POST to a custom URL
- gRPC SDK integration
- OAuth token refresh logic

This means **you cannot point Litmus Edge directly at a Zerobus endpoint**. An intermediary application (like this demo) that consumes from a Litmus-supported protocol (e.g. Kafka) and forwards to Zerobus would be required — adding a hop that eliminates the simplicity benefit of Zerobus.

**Zerobus is best suited for greenfield applications where you own and control the producer.**

---

## Delivery Guarantees

| Guarantee | Supported |
|---|---|
| At-least-once | Yes |
| Exactly-once | No — deduplicate downstream using a unique key |
| Ordering | Per-stream only |

---

## Latency (from Databricks docs)

| Metric | P50 | P95 |
|---|---|---|
| Time to durable storage | ~200ms | ~500ms |
| Time to queryable in Delta table | ~5 sec | ~30 sec |
