
import pytest

from attack_simulator.scenarios.attack_scenarios import (
    simulate_unauthorized_publishing,
)


def test_unauthorized_device_is_rejected():
    result = simulate_unauthorized_publishing(
        device_id="unknown-device"
    )

    assert result["is_authorized"] is False
    assert result["publishing_allowed"] is False


def test_unauthorized_publishing_generates_security_event():
    result = simulate_unauthorized_publishing()

    event = result["security_event"]

    assert event["event_type"] == "attack"
    assert event["attack_type"] == "Unauthorized Publishing"
    assert event["ground_truth_label"] == "attack"


def test_authorized_device_is_allowed():
    result = simulate_unauthorized_publishing(
        device_id="device01"
    )

    assert result["is_authorized"] is True
    assert result["publishing_allowed"] is True
    assert result["security_event"]["event_type"] == "normal"


def test_custom_unauthorized_device():
    result = simulate_unauthorized_publishing(
        device_id="device99",
        authorized_devices=("device01", "device02"),
    )

    assert result["device_id"] == "device99"
    assert result["publishing_allowed"] is False


def test_empty_device_id_is_rejected():
    with pytest.raises(ValueError):
        simulate_unauthorized_publishing(device_id="")


def test_empty_authorized_devices_list_is_rejected():
    with pytest.raises(ValueError):
        simulate_unauthorized_publishing(
            authorized_devices=()
        )
