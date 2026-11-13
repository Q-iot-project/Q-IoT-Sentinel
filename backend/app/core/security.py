import os
import hmac
import hashlib

from pathlib import Path
from dotenv import load_dotenv
from fastapi import Header, HTTPException


PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")


def get_device_hmac_key(device_id: str) -> str | None:
    keys = {
        "device01": os.getenv("DEVICE01_HMAC_KEY"),
        "device02": os.getenv("DEVICE02_HMAC_KEY"),
    }
    return keys.get(device_id)


def verify_device_token(
    device_id: str,
    token: str | None
) -> None:

    allowed_devices = {
        "device01": os.getenv("DEVICE01_API_TOKEN"),
        "device02": os.getenv("DEVICE02_API_TOKEN"),
    }

    expected_token = allowed_devices.get(device_id)

    if (
        not expected_token
        or not token
        or not hmac.compare_digest(expected_token, token)
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid device credentials"
        )


def verify_telemetry_signature(
    device_id: str,
    temperature: float,
    humidity: float,
    timestamp: int,
    signature: str
) -> None:

    key = get_device_hmac_key(device_id)

    if not key:
        raise HTTPException(
            status_code=401,
            detail="Unknown device"
        )

    message = (
        f"{device_id}|{temperature}|{humidity}|{timestamp}"
    )

    expected_signature = hmac.new(
        key.encode(),
        message.encode(),
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(
        expected_signature,
        signature
    ):
        raise HTTPException(
            status_code=401,
            detail="Telemetry integrity verification failed"
        )


async def verify_backend_token(
    token: str | None = Header(
        default=None,
        alias="X-Backend-Token"
    )
):

    expected_token = os.getenv("BACKEND_API_TOKEN")

    if (
        not expected_token
        or not token
        or not hmac.compare_digest(expected_token, token)
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid backend credentials"
        )

    return True
