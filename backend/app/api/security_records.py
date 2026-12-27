"""Simulation ground truth, detected alerts and offline research measurements."""
import json
from datetime import timezone
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.rbac import require_admin
from app.core.security import verify_backend_token
from app.database import get_db
from app.models.db_models import Device, SecurityAlert, SimulationEvent

router = APIRouter(prefix="/api", tags=["Security records"])
REPORT = json.loads(Path(__file__).with_name("measurements.json").read_text(encoding="utf-8"))


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_id: str = Field(pattern=r"^[A-Za-z0-9_.:-]{1,100}$")
    device_id: str = Field(pattern=r"^device[0-9]{2}$")
    event_type: Literal["normal", "attack"]
    attack_type: Literal["Replay Attack", "Sensor Manipulation",
                         "Abnormal Message Rate", "Unauthorized Publishing"] | None
    ground_truth_label: Literal["normal", "attack"]
    timestamp: AwareDatetime
    source: Literal["simulation"]

    @model_validator(mode="after")
    def validate_label(self):
        expected = "attack" if self.attack_type else "normal"
        if self.event_type != expected or self.ground_truth_label != expected:
            raise ValueError("Inconsistent scenario labels")
        return self


def event_view(row):
    label = "attack" if row.attack_type else "normal"
    return dict(event_id=row.event_id, device_id=row.device_id,
                event_type=label, ground_truth_label=label, attack_type=row.attack_type,
                timestamp=row.timestamp.astimezone(timezone.utc), source="simulation")


def alert_view(row):
    return dict(alert_id=row.alert_id, device_id=row.device_id, alert_type=row.alert_type,
                severity=row.severity, status=row.status, source="security_detection",
                timestamp=row.timestamp.astimezone(timezone.utc))


@router.post("/security-events", status_code=201, dependencies=[Depends(require_admin)])
def create_event(event: Scenario, db: Session = Depends(get_db)):
    try:
        if db.get(Device, event.device_id) is None:
            raise HTTPException(404, "Device not registered")
        query = insert(SimulationEvent).values(
            event_id=event.event_id, device_id=event.device_id, attack_type=event.attack_type,
            timestamp=event.timestamp.astimezone(timezone.utc)
        ).on_conflict_do_nothing().returning(SimulationEvent)
        row = db.scalar(query)
        if row is None:
            raise HTTPException(409, "Duplicate event ID")
        result = event_view(row)
        db.commit()
        return result
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(503, "Event storage unavailable") from None


@router.patch("/alerts/{alert_id}/resolve", dependencies=[Depends(require_admin)])
def resolve_alert(alert_id: str, db: Session = Depends(get_db)):
    try:
        row = db.get(SecurityAlert, alert_id)
        if row is None:
            raise HTTPException(404, "Unknown alert")
        row.status = "Resolved"
        result = alert_view(row)
        db.commit()
        return result
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(503, "Alert storage unavailable") from None


def latest(db, model, key, view, name, limit):
    try:
        rows = db.scalars(select(model).order_by(model.timestamp.desc(), key.desc()).limit(limit))
        result = [view(row) for row in rows]
        return {"count": len(result), name: result}
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(503, "Security records unavailable") from None


@router.get("/security-events", dependencies=[Depends(verify_backend_token)])
def events(limit: int = Query(50, ge=1, le=500), db: Session = Depends(get_db)):
    return latest(db, SimulationEvent, SimulationEvent.event_id, event_view, "events", limit)


@router.get("/alerts", dependencies=[Depends(verify_backend_token)])
def alerts(limit: int = Query(50, ge=1, le=500), db: Session = Depends(get_db)):
    return latest(db, SecurityAlert, SecurityAlert.alert_id, alert_view, "alerts", limit)


@router.get("/ml-metrics", dependencies=[Depends(verify_backend_token)])
def ml_metrics():
    return {"mlMetrics": REPORT["mlMetrics"], "source": "offline_evaluation",
            "revision": REPORT["evaluation_commit"]}


@router.get("/pqc-benchmarks", dependencies=[Depends(verify_backend_token)])
def pqc_benchmarks():
    return {"pqcBenchmarks": REPORT["pqcBenchmarks"], "source": "offline_benchmark",
            "generated_at": REPORT["pqc_generated_at"]}
