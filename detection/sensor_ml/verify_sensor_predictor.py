
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from prepare_sensor_data import prepare_sensor_data

from backend.app.ai.sensor_features import (
    FEATURE_NAMES,
    extract_sensor_features,
)

from backend.app.ai.sensor_predictor import (
    SensorAnomalyPredictor,
)

dataset = pd.read_csv(
    ROOT / "data/raw/sensor_dataset_v2.csv"
)

data = prepare_sensor_data(dataset)

predictor = SensorAnomalyPredictor()

test_data = dataset[
    dataset["simulation_run_id"].isin(
        data["test_runs"]
    )
]

metadata = data["test_metadata"]

fields = [
    "device_id",
    "sensor_id",
    "sensor_type",
    "timestamp",
    "value",
    "unit",
    "simulation_run_id",
]

checked = 0

for sensor_type in [
    "temperature",
    "pressure",
    "water-flow",
]:
    stream = test_data[
        test_data["sensor_type"] == sensor_type
    ].sort_values("timestamp").reset_index(drop=True)

    for end in [19, 99, 499, 999, 1499, 1999]:

        window = stream.iloc[end - 19:end + 1]
        readings = window[fields].to_dict("records")

        actual = extract_sensor_features(readings)

        last = window.iloc[-1]

        expected = metadata.loc[
            (metadata["sensor_type"] == sensor_type)
            & (metadata["timestamp"] == last["timestamp"])
            & (
                metadata["simulation_run_id"]
                == last["simulation_run_id"]
            ),
            FEATURE_NAMES,
        ]

        assert len(expected) == 1

        assert list(actual.columns) == FEATURE_NAMES

        np.testing.assert_allclose(
            actual.to_numpy(dtype=float),
            expected.to_numpy(dtype=float),
            rtol=1e-7,
            atol=1e-8,
        )

        result = predictor.predict(readings)

        expected_prediction = int(
            predictor.model.predict(expected)[0]
        )

        assert result["prediction"] == expected_prediction

        assert result["label"] == (
            "attack" if expected_prediction == 1
            else "normal"
        )

        assert 0 <= result["confidence"] <= 1

        checked += 1

        print(
            sensor_type,
            "Window:", end,
            "PASS",
            result,
        )

assert checked == 18

print("=" * 60)
print("Windows tested:", checked)
print("Feature parity: PASS")
print("Prediction parity: PASS")
print("Sensor predictor verification: PASS")
