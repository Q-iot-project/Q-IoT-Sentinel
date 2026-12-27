
from datetime import datetime, timezone
from uuid import uuid4
import time
from app.models.db_models import SecurityAlert
from app.services.predictions import predict_sensor
import logging

from fastapi import (
    APIRouter,
    Header,
    Depends,
    HTTPException,
    Query
)

from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_db
from app.models.telemetry import TelemetryInput

from app.core.security import (
    IntegrityMismatch,
    verify_device_token,
    verify_backend_token,
    verify_telemetry_signature
)

from app.services.telemetry_service import (
    save_telemetry,
    get_telemetry
)


router = APIRouter(
    prefix="/api/v1/telemetry",
    tags=["Telemetry"]
)

logger = logging.getLogger(__name__)

MAX_MESSAGE_AGE = 300
MAX_FUTURE_SKEW = 30


def serialize_record(record):

    return {
        "id": record.id,
        "device_id": record.device_id,
        "sensor_id": record.sensor_id,
        "sensor_type": record.sensor_type,
        "value": record.value,
        "unit": record.unit,
        "timestamp": record.timestamp,
        "received_at": record.received_at.isoformat()
    }


@router.post("/")
def receive_telemetry(
    data: TelemetryInput,
    x_device_token: str | None = Header(
        default=None,
        alias="X-Device-Token"
    ),
    db: Session = Depends(get_db)
):

    verify_device_token(
        data.device_id,
        x_device_token
    )

    now = int(time.time())

    if (
        data.timestamp < now - MAX_MESSAGE_AGE
        or data.timestamp > now + MAX_FUTURE_SKEW
    ):
        raise HTTPException(
            status_code=400,
            detail="Telemetry timestamp is invalid or expired"
        )

    try:
        verify_telemetry_signature(**data.model_dump())
    except IntegrityMismatch:
        try:
            db.add(SecurityAlert(
                alert_id=str(uuid4()), device_id=data.device_id,
                alert_type="Telemetry integrity mismatch",
                severity="Medium", status="New", timestamp=datetime.now(timezone.utc)
            ))
            db.commit()
        except SQLAlchemyError:
            db.rollback()
            logger.error("Could not persist integrity alert")
        raise

    try:

        record = save_telemetry(
            db=db,
            device_id=data.device_id,
            sensor_id=data.sensor_id,
            sensor_type=data.sensor_type,
            value=data.value,
            unit=data.unit,
            timestamp=data.timestamp
        )

    except ValueError as exc:

        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except SQLAlchemyError:

        db.rollback()

        logger.error("Telemetry database write failed")

        raise HTTPException(
            status_code=503,
            detail="Database operation failed"
        )

    # Telemetry is already committed. An unavailable model must not trigger
    # an MQTT retry, erase the reading or fabricate a normal prediction.
    stored = serialize_record(record)
    try:
        prediction = predict_sensor(db, record)
        state = "stored" if prediction else "waiting_for_window"
    except Exception:
        db.rollback()
        logger.error("Sensor prediction failed for telemetry id=%s", stored["id"])
        state = "unavailable"

    return {
        "prediction_status": state,
        "status": "accepted",
        "message": "Telemetry verified and stored",
        "data": stored
    }


@router.get(
    "/",
    dependencies=[Depends(verify_backend_token)]
)
def list_telemetry(
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db)
):

    try:

        records = get_telemetry(db, limit)

        return {
            "count": len(records),
            "records": [
                serialize_record(record)
                for record in records
            ]
        }

    except SQLAlchemyError:

        db.rollback()

        logger.error("Telemetry database read failed")

        raise HTTPException(
            status_code=503,
            detail="Database operation failed"
        )
