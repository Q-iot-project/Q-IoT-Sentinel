from datetime import datetime

from sqlalchemy import (
    String,
    Float,
    BigInteger,
    DateTime,
    ForeignKey,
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