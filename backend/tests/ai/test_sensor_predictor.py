
from copy import deepcopy

import pytest

from backend.app.ai.sensor_features import (
    FEATURE_NAMES,
    extract_sensor_features,
)

from backend.app.ai.sensor_predictor import (
    SensorAnomalyPredictor,
)


@pytest.fixture(scope="module")
def predictor():
    return SensorAnomalyPredictor()


@pytest.fixture
def readings():
    return [
        {
            "device_id": "device-01",
            "sensor_id": "sensor-01",
            "sensor_type": "temperature",
            "timestamp": 1700000000 + i,
            "value": 27.0 + i * 0.01,
            "unit": "C",
        }
        for i in range(20)
    ]


def test_valid_features(readings):
    X = extract_sensor_features(readings)
    assert X.shape == (1, 22)
    assert list(X.columns) == FEATURE_NAMES


def test_valid_prediction(predictor, readings):
    result = predictor.predict(readings)

    assert result["prediction"] in (0, 1)
    assert result["label"] == (
        "attack" if result["prediction"] == 1
        else "normal"
    )
    assert 0 <= result["confidence"] <= 1


@pytest.mark.parametrize("count", [0, 1, 19, 21])
def test_invalid_window_size(readings, count):
    data = (readings * 2)[:count]

    with pytest.raises(ValueError):
        extract_sensor_features(data)


@pytest.mark.parametrize(
    "field,value",
    [
        ("value", float("nan")),
        ("value", float("inf")),
        ("value", "invalid"),
        ("timestamp", "invalid"),
        ("timestamp", 1700000100),
        ("timestamp", 1700000008),
        ("device_id", "another-device"),
        ("sensor_id", "another-sensor"),
        ("sensor_type", "pressure"),
        ("unit", "bar"),
        ("value", None),
    ],
)
def test_invalid_readings(readings, field, value):
    data = deepcopy(readings)
    data[9][field] = value

    with pytest.raises(ValueError):
        extract_sensor_features(data)


def test_missing_field(readings):
    for reading in readings:
        del reading["value"]

    with pytest.raises(ValueError):
        extract_sensor_features(readings)


def test_unsupported_sensor(readings):
    for reading in readings:
        reading["sensor_type"] = "humidity"

    with pytest.raises(ValueError):
        extract_sensor_features(readings)


def test_wrong_unit(readings):
    for reading in readings:
        reading["unit"] = "F"

    with pytest.raises(ValueError):
        extract_sensor_features(readings)


def test_reversed_readings(readings):
    with pytest.raises(ValueError):
        extract_sensor_features(readings[::-1])


def test_mixed_simulation_runs(readings):
    for i, reading in enumerate(readings):
        reading["simulation_run_id"] = (
            "run-1" if i < 10 else "run-2"
        )

    with pytest.raises(ValueError):
        extract_sensor_features(readings)


def test_invalid_predictor_input(predictor, readings):
    with pytest.raises(ValueError):
        predictor.predict(readings[:19])


def test_missing_model(tmp_path):
    with pytest.raises(FileNotFoundError):
        SensorAnomalyPredictor(
            tmp_path / "missing_model.pkl"
        )
