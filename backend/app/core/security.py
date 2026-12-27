
import os
import hmac
import hashlib

from pathlib import Path
from dotenv import load_dotenv
from fastapi import Header, HTTPException


PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")


ALLOWED_DEVICES = {
    "device01",
    "device02",
    "device03"
}


def get_device_hmac_key(device_id: str) -> str | None:

    if device_id not in ALLOWED_DEVICES:
        return None

    return os.getenv(
        f"{device_id.upper()}_HMAC_KEY"
    )


def verify_device_token(
    device_id: str,
    token: str | None
) -> None:

    expected_token = None

    if device_id in ALLOWED_DEVICES:
        expected_token = os.getenv(
            f"{device_id.upper()}_API_TOKEN"
        )

    if (
        not expected_token
        or not token
        or not hmac.compare_digest(
            expected_token.encode("utf-8"),
            token.encode("utf-8")
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid device credentials"
        )


class IntegrityMismatch(HTTPException):
    """A device supplied valid credentials but its signature did not match."""


def verify_telemetry_signature(
    device_id: str,
    sensor_id: str,
    sensor_type: str,
    value: float,
    unit: str,
    timestamp: int,
    signature: str
) -> None:

    key_hex = get_device_hmac_key(device_id)

    if not key_hex:
        raise HTTPException(
            status_code=401,
            detail="Unknown device"
        )

    try:
        key = bytes.fromhex(key_hex)

        if len(key_hex) != 64 or len(key) != 32:
            raise ValueError("Invalid HMAC key")

    except ValueError:
        raise HTTPException(
            status_code=500,
            detail="Device security configuration error"
        )

    message = (
        f"{device_id}|{sensor_id}|{sensor_type}|"
        f"{value:.6f}|{unit}|{timestamp}"
    )

    expected_signature = hmac.new(
        key,
        message.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(
        expected_signature,
        signature
    ):
        raise IntegrityMismatch(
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
        or not hmac.compare_digest(
            expected_token.encode("utf-8"),
            token.encode("utf-8")
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid backend credentials"
        )

    return True
