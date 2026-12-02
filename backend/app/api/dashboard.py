
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.security import verify_backend_token
from app.services.telemetry_service import (
    get_devices,
    get_telemetry
)

router = APIRouter(
    prefix="/api",
    tags=["Dashboard"],
    dependencies=[Depends(verify_backend_token)]
)

ONLINE_TIMEOUT = 60


@router.get("/devices")
def list_devices(db: Session = Depends(get_db)):
    devices = get_devices(db)
    now = datetime.now(timezone.utc)

    results = []

    for device in devices:
        is_online = (
            device.last_seen is not None
            and (now - device.last_seen).total_seconds()
            <= ONLINE_TIMEOUT
        )

        results.append({
            "device_id": device.device_id,
            "sensor_id": device.sensor_id,
            "sensor_type": device.sensor_type,
            "unit": device.unit,
            "status": "online" if is_online else "offline",
            "last_seen": (
                device.last_seen.isoformat()
                if device.last_seen else None
            )
        })

    return {
        "count": len(results),
        "devices": results
    }


@router.get("/readings")
def list_readings(
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db)
):
    readings = get_telemetry(db, limit)

    return {
        "count": len(readings),
        "readings": [
            {
                "id": reading.id,
                "device_id": reading.device_id,
                "sensor_id": reading.sensor_id,
                "sensor_type": reading.sensor_type,
                "value": reading.value,
                "unit": reading.unit,
                "timestamp": reading.timestamp,
                "received_at": reading.received_at.isoformat()
            }
            for reading in readings
        ]
    }
