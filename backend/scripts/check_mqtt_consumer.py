import os
import time
import json
import hmac
import hashlib
import secrets

from fastapi import HTTPException
from pydantic import ValidationError

from app.services.mqtt_consumer import process_message
from app.database import SessionLocal
from app.models.db_models import Telemetry


DEVICES = [
    ("device01", "temp_sensor_01", "temperature", 31.2, "C"),
    ("device02", "pressure_sensor_01", "pressure", 5.1, "bar"),
    ("device03", "flow_sensor_01", "water-flow", 15.6, "L/min")
]


def create_message(device, timestamp=None):

    device_id, sensor_id, sensor_type, value, unit = device

    key_name = f"{device_id.upper()}_HMAC_KEY"

    key = os.environ[key_name]

    if timestamp is None:
        timestamp = int(time.time())

    payload = {
        "device_id": device_id,
        "sensor_id": sensor_id,
        "sensor_type": sensor_type,
        "value": value,
        "unit": unit,
        "timestamp": timestamp
    }

    canonical = (
        f"{device_id}|{sensor_id}|{sensor_type}|"
        f"{value:.6f}|{unit}|{timestamp}"
    )

    payload["signature"] = hmac.new(
        bytes.fromhex(key),
        canonical.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    topic = f"qiot/telemetry/{device_id}/{sensor_type}"

    return topic, payload


def encode(payload):
    return json.dumps(payload).encode("utf-8")


def expect_rejection(name, topic, payload, expected_error):

    try:
        process_message(topic, payload)

    except expected_error:
        print(f"PASS: {name} rejected")

    else:
        raise AssertionError(f"FAIL: {name} was accepted")


def main():

    # Temporary keys for this test process only
    for device in DEVICES:
        os.environ[
            f"{device[0].upper()}_HMAC_KEY"
        ] = secrets.token_hex(32)

    print("=== VALID MESSAGES ===")

    for device in DEVICES:

        topic, payload = create_message(device)

        record_id = process_message(
            topic,
            encode(payload)
        )

        with SessionLocal() as db:

            record = db.get(Telemetry, record_id)

            assert record is not None
            assert record.device_id == device[0]
            assert record.sensor_id == device[1]
            assert record.sensor_type == device[2]
            assert record.value == device[3]
            assert record.unit == device[4]

        print(
            f"PASS: {device[0]} stored | "
            f"Value: {device[3]} {device[4]} | "
            f"ID: {record_id}"
        )

    print("\n=== SECURITY TESTS ===")

    # Invalid HMAC
    topic, payload = create_message(DEVICES[0])
    payload["signature"] = "0" * 64

    expect_rejection(
        "Invalid HMAC",
        topic,
        encode(payload),
        HTTPException
    )

    # Incorrect MQTT topic
    topic, payload = create_message(DEVICES[0])

    expect_rejection(
        "Wrong MQTT topic",
        "qiot/telemetry/device02/pressure",
        encode(payload),
        ValueError
    )

    # Expired message with valid signature
    topic, payload = create_message(
        DEVICES[0],
        int(time.time()) - 600
    )

    expect_rejection(
        "Expired timestamp",
        topic,
        encode(payload),
        ValueError
    )

    # Invalid JSON
    expect_rejection(
        "Invalid JSON",
        topic,
        b"invalid-json",
        ValidationError
    )

    print("\nALL MQTT CONSUMER TESTS PASSED")


if __name__ == "__main__":
    main()