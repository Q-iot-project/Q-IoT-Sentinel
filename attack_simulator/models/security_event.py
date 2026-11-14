
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


VALID_EVENT_TYPES = {"normal", "attack"}

VALID_ATTACK_TYPES = {
    "Sensor Manipulation",
    "Replay Attack",
    "Abnormal Message Rate",
    "Unauthorized Publishing",
}


@dataclass
class SecurityEvent:
    event_id: str
    device_id: str
    event_type: str
    attack_type: Optional[str]
    ground_truth_label: str
    timestamp: str
    source: str = "simulation"

    def validate(self) -> None:
        """Validate the security event fields."""

        if not self.event_id:
            raise ValueError("event_id cannot be empty")

        if not self.device_id:
            raise ValueError("device_id cannot be empty")

        if self.event_type not in VALID_EVENT_TYPES:
            raise ValueError("Invalid event_type")

        if self.ground_truth_label not in VALID_EVENT_TYPES:
            raise ValueError("Invalid ground_truth_label")

        if self.event_type != self.ground_truth_label:
            raise ValueError("event_type and ground_truth_label must match")

        if self.event_type == "normal" and self.attack_type is not None:
            raise ValueError("Normal events must not have an attack_type")

        if self.event_type == "attack":
            if self.attack_type not in VALID_ATTACK_TYPES:
                raise ValueError("Invalid attack_type")

        if self.source != "simulation":
            raise ValueError("Invalid event source")

        try:
            parsed_time = datetime.fromisoformat(
                self.timestamp.replace("Z", "+00:00")
            )
        except ValueError:
            raise ValueError("Invalid ISO 8601 timestamp")

        if parsed_time.tzinfo is None:
            raise ValueError("Timestamp must include a timezone")

    def to_dict(self) -> dict:
        """Convert the event into a dictionary."""
        self.validate()

        return {
            "event_id": self.event_id,
            "device_id": self.device_id,
            "event_type": self.event_type,
            "attack_type": self.attack_type,
            "ground_truth_label": self.ground_truth_label,
            "timestamp": self.timestamp,
            "source": self.source,
        }


def create_timestamp() -> str:
    """Generate the current UTC timestamp."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
