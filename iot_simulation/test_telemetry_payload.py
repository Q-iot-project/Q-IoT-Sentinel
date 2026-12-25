import time
import json
import re

from telemetry_payload import create_payload
from telemetry_security import generate_signature

TEST_KEY = "01" * 32

sensors = [
    ("device01", "temp_sensor_01",
     "temperature", 25.60, "C"),

    ("device02", "pressure_sensor_01",
     "pressure", 4.50, "bar"),

    ("device03", "flow_sensor_01",
     "water-flow", 32.50, "L/min")
]

required_fields = {
    "device_id",
    "sensor_id",
    "sensor_type",
    "value",
    "unit",
    "timestamp",
    "signature"
}

for sensor in sensors:

    payload = create_payload(
        *sensor,
        key_hex=TEST_KEY
    )

    assert set(payload.keys()) == required_fields

    assert type(payload["timestamp"]) is int
    assert abs(time.time() - payload["timestamp"]) < 5

    assert re.fullmatch(
        r"[0-9a-f]{64}", payload["signature"]
    )

    unsigned_data = payload.copy()
    signature = unsigned_data.pop("signature")

    assert signature == generate_signature(
        **unsigned_data,
        key_hex=TEST_KEY
    )

    message = json.dumps(payload, allow_nan=False)
    assert json.loads(message) == payload

    print(f"PASS: {payload['sensor_type']}")
    print(json.dumps(payload, indent=4))
    print()

print("All telemetry payload tests passed.")