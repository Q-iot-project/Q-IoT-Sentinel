
import pytest

from attack_simulator.scenarios.attack_scenarios import (
    simulate_abnormal_message_rate,
)


def test_normal_message_rate():
    result = simulate_abnormal_message_rate(
        message_count=5,
        duration_seconds=1,
        threshold_per_second=5,
    )

    assert result["actual_rate"] == 5
    assert result["is_abnormal"] is False
    assert result["security_event"]["event_type"] == "normal"


def test_abnormal_message_rate():
    result = simulate_abnormal_message_rate(
        message_count=50,
        duration_seconds=1,
        threshold_per_second=5,
    )

    assert result["actual_rate"] == 50
    assert result["is_abnormal"] is True
    assert result["security_event"]["attack_type"] == (
        "Abnormal Message Rate"
    )


def test_message_rate_calculation():
    result = simulate_abnormal_message_rate(
        message_count=100,
        duration_seconds=2,
    )

    assert result["actual_rate"] == 50


def test_zero_duration_is_rejected():
    with pytest.raises(ValueError):
        simulate_abnormal_message_rate(duration_seconds=0)


def test_zero_message_count_is_rejected():
    with pytest.raises(ValueError):
        simulate_abnormal_message_rate(message_count=0)
