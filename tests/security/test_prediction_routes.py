"""Run only against a disposable migrated PostgreSQL with the CI database name."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import time
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.main import app
from app.models.db_models import Device
from app.seed_devices import DEVICES
from app.services import predictions

pytestmark = pytest.mark.skipif(
    engine.url.database != "qiot_security_test" or engine.url.host != "127.0.0.1",
    reason="Only on disposable CI database")
ADMIN = {"Authorization": "Bearer " + "a" * 40}
READ = {"X-Backend-Token": "dashboard-test"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ADMIN_API_TOKEN", "a" * 40)
    monkeypatch.setenv("STUDENT_API_TOKEN", "s" * 40)
    monkeypatch.setenv("BACKEND_API_TOKEN", READ["X-Backend-Token"])
    monkeypatch.setenv("DEVICE01_API_TOKEN", "fixture")
    monkeypatch.setenv("DEVICE01_HMAC_KEY", "11" * 32)
    with engine.connect() as conn:
        tx = conn.begin()

        def session():
            with Session(conn, join_transaction_mode="create_savepoint") as db:
                yield db

        app.dependency_overrides[get_db] = session
        try:
            with Session(conn, join_transaction_mode="create_savepoint") as db:
                db.merge(Device(**DEVICES[0]))
                db.commit()
            with TestClient(app) as test:
                yield test
        finally:
            app.dependency_overrides.pop(get_db)
            tx.rollback()


def send(client, timestamp):
    msg = f"device01|temp_sensor_01|temperature|27.000000|C|{timestamp}"
    sig = hmac.new(bytes.fromhex("11"*32), msg.encode(), hashlib.sha256).hexdigest()
    r = client.post("/api/v1/telemetry/", headers={"X-Device-Token": "fixture"},
                    json=dict(DEVICES[0], value=27, timestamp=timestamp, signature=sig))
    assert r.status_code == 200
    return r.json()


def test_window_and_failure(client, monkeypatch):
    from app.ai.sensor_features import extract_sensor_features
    model = Mock()
    model.predict.return_value = dict(label="attack", confidence=0.91)
    monkeypatch.setattr(predictions, "sensor_model", lambda: model)
    start = int(time.time()) - 65
    for i in range(19):
        assert send(client, start+i)["prediction_status"] == "waiting_for_window"
    model.predict.assert_not_called()
    row = send(client, start+19)
    assert row["prediction_status"] == "stored"
    assert extract_sensor_features(model.predict.call_args.args[0]).shape == (1, 22)
    assert client.get("/api/detections").status_code == 401
    r = client.get("/api/detections?limit=1", headers=READ).json()["detections"][0]
    assert (r["telemetry_id"], r["prediction"]) == (row["data"]["id"], "Attack")
    model.predict.side_effect = RuntimeError()
    assert send(client, start+20)["prediction_status"] == "unavailable"
    assert send(client, start+22)["prediction_status"] == "waiting_for_window"
    assert send(client, start+22)["prediction_status"] == "waiting_for_window"
    assert client.get("/api/detections", headers=READ).json()["count"] == 1
    assert client.get("/api/readings", headers=READ).json()["count"] == 23


def example():
    path = Path(__file__).resolve().parents[2] / "network_simulation/samples/reference_inputs.json"
    return dict(device_id="device01", features=json.loads(path.read_text())["samples"][0]["features"])


def test_network(client, monkeypatch):
    data = example()
    model = Mock(feature_names=list(data["features"]))
    model.predict.return_value = dict(label="normal", confidence=0.84)
    monkeypatch.setattr(predictions, "network_model", lambda: model)
    url = "/api/predictions/network"
    assert client.post(url, json=data).status_code == 401
    assert client.post(url, json=data, headers={"Authorization": "Bearer " + "s"*40}).status_code == 403
    assert client.post(url, json=dict(data, Attack_label=0), headers=ADMIN).status_code == 422
    response = client.post(url, json=data, headers=ADMIN)
    assert response.json()["prediction"] == "Normal"
    assert client.get("/api/detections", headers=READ).json()["detections"] == [response.json()]
    assert client.get("/api/detections?source=sensor", headers=READ).json()["count"] == 0
    assert client.get("/api/detections?source=network", headers=READ).json()["count"] == 1
    assert client.get("/api/detections?source=other", headers=READ).status_code == 422
    data["features"]["unknown"] = data["features"].pop("tcp.len")
    assert client.post(url, json=data, headers=ADMIN).status_code == 422
    model.predict.assert_called_once()


def test_with_real_models(client):
    start = int(time.time()) - 30
    for i in range(20):
        row = send(client, start+i)
    assert row["prediction_status"] == "stored"
    assert client.post("/api/predictions/network", json=example(), headers=ADMIN).status_code == 200
    items = client.get("/api/detections", headers=READ).json()["detections"]
    assert {item["source"] for item in items} == {"sensor", "network"}
    assert all(0 <= item["score"] <= 1 for item in items)


def test_dashboard_security_records(client):
    for path in ("security-events", "alerts", "ml-metrics", "pqc-benchmarks"):
        assert client.get("/api/" + path).status_code == 401
        assert client.get("/api/" + path, headers=READ).status_code == 200
    scenario = dict(event_id="lab-01", device_id="device01", event_type="attack",
                    ground_truth_label="attack", attack_type="Sensor Manipulation",
                    timestamp="2026-12-24T12:00:00Z", source="simulation")
    url = "/api/security-events"
    assert client.post(url, json=scenario, headers=READ).status_code == 401
    assert client.post(url, json=dict(scenario, attack_type=None), headers=ADMIN).status_code == 422
    assert client.post(url, json=scenario, headers=ADMIN).status_code == 201
    assert client.post(url, json=scenario, headers=ADMIN).status_code == 409
    assert client.get(url, headers=READ).json()["events"][0]["event_id"] == "lab-01"
    payload = dict(DEVICES[0], value=27, timestamp=int(time.time()), signature="0"*64)
    assert client.post("/api/v1/telemetry/", json=payload).status_code == 401
    assert client.get("/api/alerts", headers=READ).json()["count"] == 0
    response = client.post("/api/v1/telemetry/", json=payload, headers={"X-Device-Token": "fixture"})
    assert response.status_code == 401
    alerts = client.get("/api/alerts", headers=READ).json()["alerts"]
    assert len(alerts) == 1 and alerts[0]["status"] == "New"
    assert "signature" not in alerts[0]
    assert client.get("/api/readings", headers=READ).json()["count"] == 0
    assert client.get("/api/detections", headers=READ).json()["count"] == 0
    path = "/api/alerts/" + alerts[0]["alert_id"] + "/resolve"
    assert client.patch(path, headers=READ).status_code == 401
    assert client.patch(path, headers=ADMIN).json()["status"] == "Resolved"
    assert client.get("/api/alerts", headers=READ).json()["alerts"][0]["status"] == "Resolved"
