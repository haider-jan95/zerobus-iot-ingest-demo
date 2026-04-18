"""
Simulates a stream of IoT sensor readings from industrial devices.
Used by both rest_demo.py and grpc_demo.py as the data source.
"""

import random
import time

DEVICES = ["PLC-001", "PLC-002", "SENSOR-A1", "SENSOR-B3", "LGV-007"]

TAGS = {
    "temperature": ("°C",  15.0,  95.0),
    "pressure":    ("PSI", 10.0, 120.0),
    "humidity":    ("%",    0.0, 100.0),
    "vibration":   ("mm/s", 0.0,  25.0),
    "rpm":         ("RPM",  0.0, 3000.0),
}


def generate_reading() -> dict:
    device_id = random.choice(DEVICES)
    tag_name, (unit, low, high) = random.choice(list(TAGS.items()))
    return {
        "device_id": device_id,
        "tag_name":  tag_name,
        "value":     round(random.uniform(low, high), 4),
        "unit":      unit,
        "timestamp": int(time.time() * 1_000_000),  # microseconds since epoch
    }


def reading_stream(count: int = 10, delay: float = 0.2):
    for _ in range(count):
        yield generate_reading()
        time.sleep(delay)
