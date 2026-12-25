"""Legacy synthetic event endpoints with server-side role enforcement."""
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, Query

from ..core.rbac import authenticate_role, require_admin
from ..schemas import SensorEventIn

router = APIRouter(tags=["Events"])
EVENTS: list[dict] = []


@router.post("/events", status_code=201, dependencies=[Depends(require_admin)])
def ingest_event(event: SensorEventIn):
    stored = event.model_dump(mode="json")
    stored["event_id"] = str(uuid4())
    stored["received_at"] = datetime.now(timezone.utc).isoformat()
    EVENTS.append(stored)
    return stored


@router.get("/events", dependencies=[Depends(authenticate_role)])
def list_events(limit: int = Query(50, ge=1, le=500)):
    return list(reversed(EVENTS))[:limit]
