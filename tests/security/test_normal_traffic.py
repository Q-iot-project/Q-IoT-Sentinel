
import pytest

from attack_simulator.scenarios.attack_scenarios import (
    simulate_normal_traffic,
)


def test_normal_traffic_generates_normal_event():
    result = simulate_normal_traffic()

    event = result["security_event"]

    assert event["event_type"] == "normal"
    assert event["ground_truth_label"] == "normal"
    assert event["attack_type"] is None


def test_normal_traffic_rate_is_below_threshold():
    result = simulate_normal_traffic()

    assert result["actual_rate"] <= result["threshold_per_second"]
    assert result["is_normal"] is True


def test_normal_traffic_uses_requested_device():
    result = simulate_normal_traffic(device_id="device02")

    assert result["device_id"] == "device02"
    assert result["security_event"]["device_id"] == "device02"


def test_normal_traffic_rejects_empty_device():
    with pytest.raises(ValueError):
        simulate_normal_traffic(device_id="")


def test_normal_traffic_rejects_zero_duration():
    with pytest.raises(ValueError):
        simulate_normal_traffic(duration_seconds=0)


def test_normal_traffic_rejects_rate_above_threshold():
    with pytest.raises(ValueError):
        simulate_normal_traffic(
            message_count=50,
            duration_seconds=1.0,
            threshold_per_second=5.0,
        )
