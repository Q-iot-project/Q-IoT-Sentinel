import pytest
from fastapi.testclient import TestClient

from app.main import app, EVENTS

client = TestClient(app)

SAMPLE = {
    "device_id": "sensor-001",
    "timestamp": "2026-11-09T10:00:00Z",
    "sensor_type": "temperature",
    "value": 24.5,
    "unit": "C",
    "metadata": {"room": "lab-1"},
}


@pytest.fixture(autouse=True)
def clear_events(monkeypatch):
    # قائمة فاضية قبل وبعد كل اختبار، حتى ما يتأثروا ببعض
    monkeypatch.setenv("STUDENT_API_TOKEN", "synthetic-student-" + "s" * 32)
    monkeypatch.setenv("ADMIN_API_TOKEN", "synthetic-admin-" + "a" * 32)
    client.headers["Authorization"] = "Bearer synthetic-admin-" + "a" * 32
    EVENTS.clear()
    yield
    EVENTS.clear()
    client.headers.pop("Authorization", None)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_ingest_valid_event():
    r = client.post("/events", json=SAMPLE)
    assert r.status_code == 201
    body = r.json()
    assert body["device_id"] == "sensor-001"
    assert body["event_id"]
    assert body["received_at"]


def test_recent_events_newest_first_and_limit():
    for i in range(3):
        client.post("/events", json={**SAMPLE, "value": float(i)})
    r = client.get("/events", params={"limit": 2})
    assert r.status_code == 200
    assert [e["value"] for e in r.json()] == [2.0, 1.0]


@pytest.mark.parametrize(
    "patch",
    [
        {"sensor_type": "banana"},
        {"value": "not-a-number"},
        {"timestamp": "2026-11-09T10:00:00"},  # بدون منطقة زمنية
        {"device_id": ""},
        {"device_id": "bad id!"},
        {"unexpected_field": 1},  # حقل زيادة
    ],
)
def test_invalid_payload_rejected(patch):
    r = client.post("/events", json={**SAMPLE, **patch})
    assert r.status_code == 422
    assert EVENTS == []  # الحدث الخاطئ ما انخزن


def test_missing_required_field():
    payload = {k: v for k, v in SAMPLE.items() if k != "unit"}
    r = client.post("/events", json=payload)
    assert r.status_code == 422


def test_limit_bounds():
    assert client.get("/events", params={"limit": 0}).status_code == 422
    assert client.get("/events", params={"limit": 1000}).status_code == 422
