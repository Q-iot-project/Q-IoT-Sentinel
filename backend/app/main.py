from datetime import datetime, timezone
from uuid import uuid4
from .api.dashboard import router as dashboard_router
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from .schemas import SensorEventIn
from .api.telemetry import router as telemetry_router
from .core.rate_limit import SecurityRateLimitMiddleware

app = FastAPI(title="Q-IoT Sentinel Backend", version="0.1.0")
app.add_middleware(SecurityRateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000"
    ],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["Content-Type", "X-Backend-Token"]
)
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
app.include_router(dashboard_router)