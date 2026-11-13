import time

from fastapi import APIRouter, Header, Depends, HTTPException

from app.models.telemetry import TelemetryInput

from app.core.security import (
    verify_device_token,
    verify_backend_token,
    verify_telemetry_signature
)

router = APIRouter(
    prefix="/api/v1/telemetry",
    tags=["Telemetry"]
)

telemetry_records = []

MAX_MESSAGE_AGE = 300
MAX_FUTURE_SKEW = 30


@router.post("/")
async def receive_telemetry(
    data: TelemetryInput,
    x_device_token: str | None = Header(
        default=None,
        alias="X-Device-Token"
    )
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

    verify_telemetry_signature(
        data.device_id,
        data.temperature,
        data.humidity,
        data.timestamp,
        data.signature
    )

    record = data.model_dump(exclude={"signature"})

    telemetry_records.append(record)

    return {
        "status": "accepted",
        "message": "Telemetry integrity verified",
        "data": record
    }


@router.get(
    "/",
    dependencies=[Depends(verify_backend_token)]
)
async def get_telemetry():

    return {
        "count": len(telemetry_records),
        "records": telemetry_records
    }
