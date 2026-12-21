
import os
import time
import hmac
import hashlib

from fastapi.testclient import TestClient

# Temporary test credentials
os.environ["DEVICE01_HMAC_KEY"] = "11" * 32
os.environ["DEVICE01_API_TOKEN"] = "local-test-token"
os.environ["BACKEND_API_TOKEN"] = "local-backend-test-token"

from app.main import app

client = TestClient(app)

timestamp = int(time.time())

payload = {
    "device_id": "device01",
    "sensor_id": "temp_sensor_01",
    "sensor_type": "temperature",
    "value": 27.5,
    "unit": "C",
    "timestamp": timestamp
}

message = (
    f"device01|temp_sensor_01|temperature|"
    f"27.500000|C|{timestamp}"
)

payload["signature"] = hmac.new(
    bytes.fromhex("11" * 32),
    message.encode("utf-8"),
    hashlib.sha256
).hexdigest()

response = client.post(
    "/api/v1/telemetry/",
    json=payload,
    headers={
        "X-Device-Token": "local-test-token"
    }
)

print("POST STATUS:", response.status_code)
print("POST RESPONSE:", response.json())

assert response.status_code == 200

record_id = response.json()["data"]["id"]

response = client.get(
    "/api/v1/telemetry/",
    headers={
        "X-Backend-Token": "local-backend-test-token"
    }
)

print("GET STATUS:", response.status_code)

assert response.status_code == 200

records = response.json()["records"]

assert any(
    record["id"] == record_id
    and record["value"] == 27.5
    for record in records
)

print("Saved reading ID:", record_id)
print("PASS: Telemetry stored and retrieved from PostgreSQL")
