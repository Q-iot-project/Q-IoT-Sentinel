
import pytest

from attack_simulator.scenarios.attack_scenarios import (
    simulate_sensor_manipulation,
)


def test_sensor_manipulation_generates_modified_reading():
    result = simulate_sensor_manipulation()

    normal = result["normal_reading"]["temperature"]
    manipulated = result["manipulated_reading"]["temperature"]

    assert normal == 25.0
    assert manipulated == 95.0
    assert normal != manipulated


def test_sensor_manipulation_generates_security_event():
    result = simulate_sensor_manipulation()

    event = result["security_event"]

    assert event["event_type"] == "attack"
    assert event["attack_type"] == "Sensor Manipulation"
    assert event["ground_truth_label"] == "attack"
    assert event["source"] == "simulation"


def test_sensor_manipulation_uses_requested_device():
    result = simulate_sensor_manipulation(device_id="device02")

    assert result["security_event"]["device_id"] == "device02"


def test_sensor_manipulation_rejects_identical_readings():
    with pytest.raises(ValueError):
        simulate_sensor_manipulation(
            normal_temperature=25.0,
            manipulated_temperature=25.0,
        )
