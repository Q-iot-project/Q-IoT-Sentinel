from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.db_models import Device, Telemetry


def save_telemetry(
    db: Session,
    device_id: str,
    sensor_id: str,
    sensor_type: str,
    value: float,
    unit: str,
    timestamp: int
) -> Telemetry:

    device = db.get(Device, device_id, with_for_update=True)

    if device is None:
        raise ValueError("Device not registered")

    if (
        device.sensor_id != sensor_id
        or device.sensor_type != sensor_type
        or device.unit != unit
    ):
        raise ValueError("Sensor information does not match device")

    now = datetime.now(timezone.utc)

    record = Telemetry(
        device_id=device_id,
        sensor_id=sensor_id,
        sensor_type=sensor_type,
        value=value,
        unit=unit,
        timestamp=timestamp,
        received_at=now
    )

    try:
        db.add(record)

        device.last_seen = now

        db.commit()
        db.refresh(record)

        return record

    except Exception:
        db.rollback()
        raise


def get_telemetry(
    db: Session,
    limit: int = 50
) -> list[Telemetry]:

    if not 1 <= limit <= 500:
        raise ValueError("Limit must be between 1 and 500")

    statement = (
        select(Telemetry)
        .order_by(Telemetry.id.desc())
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def get_devices(db: Session) -> list[Device]:

    statement = (
        select(Device)
        .order_by(Device.device_id)
    )

    return list(db.scalars(statement).all())