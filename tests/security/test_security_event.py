
import pytest

from attack_simulator.models.security_event import SecurityEvent


def test_valid_normal_event():
    event = SecurityEvent(
        event_id="evt-001",
        device_id="device01",
        event_type="normal",
        attack_type=None,
        ground_truth_label="normal",
        timestamp="2026-11-14T10:00:00Z",
    )

    result = event.to_dict()

    assert result["event_type"] == "normal"
    assert result["attack_type"] is None


def test_valid_attack_event():
    event = SecurityEvent(
        event_id="evt-002",
        device_id="device01",
        event_type="attack",
        attack_type="Replay Attack",
        ground_truth_label="attack",
        timestamp="2026-11-14T10:05:00Z",
    )

    result = event.to_dict()

    assert result["attack_type"] == "Replay Attack"
    assert result["ground_truth_label"] == "attack"


def test_normal_event_cannot_have_attack_type():
    event = SecurityEvent(
        event_id="evt-003",
        device_id="device01",
        event_type="normal",
        attack_type="Replay Attack",
        ground_truth_label="normal",
        timestamp="2026-11-14T10:10:00Z",
    )

    with pytest.raises(ValueError):
        event.to_dict()


def test_event_type_must_match_ground_truth():
    event = SecurityEvent(
        event_id="evt-004",
        device_id="device01",
        event_type="normal",
        attack_type=None,
        ground_truth_label="attack",
        timestamp="2026-11-14T10:15:00Z",
    )

    with pytest.raises(ValueError):
        event.to_dict()


def test_timestamp_must_include_timezone():
    event = SecurityEvent(
        event_id="evt-005",
        device_id="device01",
        event_type="normal",
        attack_type=None,
        ground_truth_label="normal",
        timestamp="2026-11-14T10:20:00",
    )

    with pytest.raises(ValueError):
        event.to_dict()
