from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI, Query

from .schemas import SensorEventIn
from .api.telemetry import router as telemetry_router

app = FastAPI(title="Q-IoT Sentinel Backend", version="0.1.0")

# تخزين مؤقت بالذاكرة (رح نبدّله بقاعدة بيانات لاحقاً)
EVENTS: list[dict] = []


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/events", status_code=201)
def ingest_event(event: SensorEventIn):
    stored = event.model_dump(mode="json")
    stored["event_id"] = str(uuid4())
    stored["received_at"] = datetime.now(timezone.utc).isoformat()
    EVENTS.append(stored)
    return stored


@app.get("/events")
def list_events(limit: int = Query(50, ge=1, le=500)):
    return list(reversed(EVENTS))[:limit]

app.include_router(telemetry_router)
