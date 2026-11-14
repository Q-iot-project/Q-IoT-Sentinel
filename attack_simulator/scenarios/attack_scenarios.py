
import math
from uuid import uuid4

from attack_simulator.models.security_event import (
    SecurityEvent,
    create_timestamp,
)


def simulate_sensor_manipulation(
    device_id="device01",
    normal_temperature=25.0,
    manipulated_temperature=95.0,
):
    """Simulate a sensor manipulation scenario."""

    if not device_id:
        raise ValueError("device_id cannot be empty")

    if normal_temperature == manipulated_temperature:
        raise ValueError("Normal and manipulated temperatures must differ")

    event = SecurityEvent(
        event_id=str(uuid4()),
        device_id=device_id,
        event_type="attack",
        attack_type="Sensor Manipulation",
        ground_truth_label="attack",
        timestamp=create_timestamp(),
    )

    return {
        "normal_reading": {
            "temperature": normal_temperature,
            "unit": "C",
        },
        "manipulated_reading": {
            "temperature": manipulated_temperature,
            "unit": "C",
        },
        "security_event": event.to_dict(),
    }


def simulate_replay_attack(device_id="device01"):
    """Simulate replaying an identical telemetry message."""

    if not device_id:
        raise ValueError("device_id cannot be empty")

    original_message = {
        "message_id": str(uuid4()),
        "device_id": device_id,
        "temperature": 25.0,
        "humidity": 60.0,
        "timestamp": create_timestamp(),
    }

    # Create an identical copy to represent a replayed message.
    replayed_message = original_message.copy()

    event = SecurityEvent(
        event_id=str(uuid4()),
        device_id=device_id,
        event_type="attack",
        attack_type="Replay Attack",
        ground_truth_label="attack",
        timestamp=create_timestamp(),
    )

    return {
        "original_message": original_message,
        "replayed_message": replayed_message,
        "security_event": event.to_dict(),
    }


def simulate_abnormal_message_rate(
    device_id="device01",
    message_count=50,
    duration_seconds=1.0,
    threshold_per_second=5.0,
):
    """Simulate an abnormal message rate using synthetic data."""

    if not device_id:
        raise ValueError("device_id cannot be empty")

    if message_count <= 0:
        raise ValueError("message_count must be positive")

    if (
        not math.isfinite(duration_seconds)
        or duration_seconds <= 0
    ):
        raise ValueError("duration_seconds must be a finite positive number")

    if (
        not math.isfinite(threshold_per_second)
        or threshold_per_second <= 0
    ):
        raise ValueError("threshold_per_second must be a finite positive number")

    actual_rate = message_count / duration_seconds
    is_abnormal = actual_rate > threshold_per_second

    event_type = "attack" if is_abnormal else "normal"

    event = SecurityEvent(
        event_id=str(uuid4()),
        device_id=device_id,
        event_type=event_type,
        attack_type=(
            "Abnormal Message Rate" if is_abnormal else None
        ),
        ground_truth_label=event_type,
        timestamp=create_timestamp(),
    )

    return {
        "device_id": device_id,
        "message_count": message_count,
        "duration_seconds": duration_seconds,
        "actual_rate": actual_rate,
        "threshold_per_second": threshold_per_second,
        "is_abnormal": is_abnormal,
        "security_event": event.to_dict(),
    }


def simulate_unauthorized_publishing(
    device_id="unknown-device",
    authorized_devices=("device01", "device02"),
):
    """Simulate an authorization decision for a publishing device."""

    if not device_id:
        raise ValueError("device_id cannot be empty")

    if not authorized_devices:
        raise ValueError("authorized_devices cannot be empty")

    is_authorized = device_id in authorized_devices

    event_type = "normal" if is_authorized else "attack"

    event = SecurityEvent(
        event_id=str(uuid4()),
        device_id=device_id,
        event_type=event_type,
        attack_type=(
            None if is_authorized else "Unauthorized Publishing"
        ),
        ground_truth_label=event_type,
        timestamp=create_timestamp(),
    )

    return {
        "device_id": device_id,
        "is_authorized": is_authorized,
        "publishing_allowed": is_authorized,
        "security_event": event.to_dict(),
    }

def simulate_normal_traffic(
    device_id="device01",
    message_count=3,
    duration_seconds=1.0,
    threshold_per_second=5.0,
):
    """Simulate normal IoT telemetry traffic using synthetic data."""

    if not device_id:
        raise ValueError("device_id cannot be empty")

    if message_count <= 0:
        raise ValueError("message_count must be positive")

    if (
        not math.isfinite(duration_seconds)
        or duration_seconds <= 0
    ):
        raise ValueError("duration_seconds must be a finite positive number")

    if (
        not math.isfinite(threshold_per_second)
        or threshold_per_second <= 0
    ):
        raise ValueError("threshold_per_second must be a finite positive number")

    actual_rate = message_count / duration_seconds

    if actual_rate > threshold_per_second:
        raise ValueError(
            "Traffic rate exceeds the normal traffic threshold"
        )

    event = SecurityEvent(
        event_id=str(uuid4()),
        device_id=device_id,
        event_type="normal",
        attack_type=None,
        ground_truth_label="normal",
        timestamp=create_timestamp(),
    )

    return {
        "device_id": device_id,
        "message_count": message_count,
        "duration_seconds": duration_seconds,
        "actual_rate": actual_rate,
        "threshold_per_second": threshold_per_second,
        "is_normal": True,
        "security_event": event.to_dict(),
    }
