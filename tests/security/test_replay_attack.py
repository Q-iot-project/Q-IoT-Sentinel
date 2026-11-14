
import pytest

from attack_simulator.scenarios.attack_scenarios import (
    simulate_replay_attack,
)


def test_replayed_message_is_identical_to_original():
    result = simulate_replay_attack()

    original = result["original_message"]
    replayed = result["replayed_message"]

    assert original == replayed


def test_replayed_message_keeps_original_timestamp():
    result = simulate_replay_attack()

    original = result["original_message"]
    replayed = result["replayed_message"]

    assert replayed["timestamp"] == original["timestamp"]


def test_replay_attack_generates_correct_security_event():
    result = simulate_replay_attack()

    event = result["security_event"]

    assert event["event_type"] == "attack"
    assert event["attack_type"] == "Replay Attack"
    assert event["ground_truth_label"] == "attack"
    assert event["source"] == "simulation"


def test_replay_attack_uses_requested_device():
    result = simulate_replay_attack(device_id="device02")

    assert result["original_message"]["device_id"] == "device02"
    assert result["replayed_message"]["device_id"] == "device02"


def test_replay_attack_rejects_empty_device_id():
    with pytest.raises(ValueError):
        simulate_replay_attack(device_id="")
