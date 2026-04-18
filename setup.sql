-- Run this in your Databricks SQL editor before running any demo scripts.
-- Replace your_catalog and your_schema with your actual catalog and schema names.

-- Step 1: Create the target table
-- Zerobus NEVER auto-creates tables — you must create it yourself.
-- The table schema is the contract. Zerobus validates every record against it.
CREATE TABLE IF NOT EXISTS your_catalog.your_schema.iot_sensor_data (
    device_id   STRING   NOT NULL,
    tag_name    STRING   NOT NULL,
    value       DOUBLE,
    unit        STRING,
    timestamp   BIGINT   NOT NULL
);

-- Step 2: Grant permissions to your service principal
-- Replace <client-id> with your service principal's Application ID (UUID)
GRANT USE CATALOG ON CATALOG your_catalog TO `<client-id>`;
GRANT USE SCHEMA ON SCHEMA your_catalog.your_schema TO `<client-id>`;
GRANT MODIFY, SELECT ON TABLE your_catalog.your_schema.iot_sensor_data TO `<client-id>`;

-- Step 3: After running the demo, query your data
SELECT * FROM your_catalog.your_schema.iot_sensor_data
ORDER BY timestamp DESC
LIMIT 100;
