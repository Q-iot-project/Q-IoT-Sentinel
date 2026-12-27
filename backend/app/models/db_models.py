from datetime import datetime

from sqlalchemy import (
    String,
    Float,
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    func
)

from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


# Devices Table
class Device(Base):
    __tablename__ = "devices"

    device_id: Mapped[str] = mapped_column(
        String(64),
        primary_key=True
    )

    sensor_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False
    )

    sensor_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False
    )

    unit: Mapped[str] = mapped_column(
        String(16),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    last_seen: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )


# Telemetry Table
class Telemetry(Base):
    __table_args__ = (Index("ix_telemetry_window", "device_id", "sensor_id", "id"),)
    __tablename__ = "telemetry"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    device_id: Mapped[str] = mapped_column(
        ForeignKey("devices.device_id"),
        nullable=False,
        index=True
    )

    sensor_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False
    )

    sensor_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False
    )

    value: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    unit: Mapped[str] = mapped_column(
        String(16),
        nullable=False
    )

    timestamp: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        index=True
    )

    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

class Prediction(Base):
    __tablename__ = "predictions"

    prediction_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.device_id"))
    telemetry_id: Mapped[int | None] = mapped_column(ForeignKey("telemetry.id"), unique=True)
    source: Mapped[str] = mapped_column(String(12))
    label: Mapped[str] = mapped_column(String(12))
    score: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class SimulationEvent(Base):
    __tablename__ = "simulation_events"
    event_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.device_id"))
    attack_type: Mapped[str | None] = mapped_column(String(48))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class SecurityAlert(Base):
    __tablename__ = "security_alerts"
    alert_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.device_id"))
    alert_type: Mapped[str] = mapped_column(String(80))
    severity: Mapped[str] = mapped_column(String(12))
    status: Mapped[str] = mapped_column(String(12))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
