import os
import time
import hmac
import hashlib
import secrets

from fastapi.testclient import TestClient

# Temporary credentials for this test process only
devices = [
    {
        "device_id": "device01",
        "sensor_id": "temp_sensor_01",
        "sensor_type": "temperature",
        "value": 29.5,
        "unit": "C"
    },
    {
        "device_id": "device02",
        "sensor_id": "pressure_sensor_01",
        "sensor_type": "pressure",
        "value": 4.2,
        "unit": "bar"
    },
    {
        "device_id": "device03",
        "sensor_id": "flow_sensor_01",
        "sensor_type": "water-flow",
        "value": 12.8,
        "unit": "L/min"
    }
]

for device in devices:
    prefix = device["device_id"].upper()

    os.environ[f"{prefix}_HMAC_KEY"] = secrets.token_hex(32)
    os.environ[f"{prefix}_API_TOKEN"] = secrets.token_hex(32)

os.environ["BACKEND_API_TOKEN"] = secrets.token_hex(32)

from app.main import app


def main():
    client = TestClient(app)
    saved_ids = {}

    for device in devices:

        payload = device.copy()
        payload["timestamp"] = int(time.time())

        prefix = payload["device_id"].upper()

        message = (
            f"{payload['device_id']}|"
            f"{payload['sensor_id']}|"
            f"{payload['sensor_type']}|"
            f"{payload['value']:.6f}|"
            f"{payload['unit']}|"
            f"{payload['timestamp']}"
        )

        payload["signature"] = hmac.new(
            bytes.fromhex(os.environ[f"{prefix}_HMAC_KEY"]),
            message.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

        response = client.post(
            "/api/v1/telemetry/",
            json=payload,
            headers={
                "X-Device-Token":
                    os.environ[f"{prefix}_API_TOKEN"]
            }
        )

        print("=" * 45)
        print("DEVICE:", payload["device_id"])
        print("VALUE:", payload["value"], payload["unit"])
        print("STATUS:", response.status_code)

        assert response.status_code == 200, response.text

        saved_ids[payload["device_id"]] = (
            response.json()["data"]["id"]
        )

        print("SAVED ID:", saved_ids[payload["device_id"]])

    headers = {
        "X-Backend-Token": os.environ["BACKEND_API_TOKEN"]
    }

    response = client.get("/api/readings", headers=headers)

    assert response.status_code == 200, response.text

    readings = response.json()["readings"]

    for device in devices:
        assert any(
            record["id"] == saved_ids[device["device_id"]]
            and record["device_id"] == device["device_id"]
            and record["value"] == device["value"]
            for record in readings
        )

    response = client.get("/api/devices", headers=headers)

    assert response.status_code == 200, response.text

    print("=" * 45)
    print("DEVICES:", response.json())
    print("=" * 45)
    print("PASS: All three sensors stored and retrieved successfully")


if __name__ == "__main__":
    main()