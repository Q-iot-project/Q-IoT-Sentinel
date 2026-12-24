import time
from telemetry_security import generate_signature


def create_payload(
    device_id,
    sensor_id,
    sensor_type,
    value,
    unit,
    key_hex
):
    timestamp = int(time.time())

    payload = {
        "device_id": device_id,
        "sensor_id": sensor_id,
        "sensor_type": sensor_type,
        "value": value,
        "unit": unit,
        "timestamp": timestamp
    }

    payload["signature"] = generate_signature(
        **payload,
        key_hex=key_hex
    )

    return payload