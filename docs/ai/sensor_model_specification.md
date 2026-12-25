
# Q-IoT Sentinel — Sensor Model Specification

## 1. Overview

- Author: Zaid Kanaan
- Role: AI & Quantum Machine Learning Research Engineer
- Model: RandomForestClassifier
- Task: Industrial IoT Sensor Anomaly Detection
- Input features: 22
- Output classes: Normal (0), Attack (1)
- Status: Internal predictor implemented and tested.
  End-to-end integration pending.

The sensor predictor is independent of the network
traffic intrusion detection predictor.

## 2. Implementation Files

- backend/app/ai/sensor_features.py
- backend/app/ai/sensor_predictor.py
- backend/app/ai/models/random_forest_sensor_model.pkl
- backend/tests/ai/test_sensor_predictor.py
- detection/sensor_ml/verify_sensor_predictor.py

## 3. Supported Sensors

| Sensor type | Required unit |
|---|---|
| temperature | C |
| pressure | bar |
| water-flow | L/min |

Sensor type names and measurement units are
case-sensitive.

Any alternative simulator units must be normalized
before calling the predictor.

## 4. Input Contract

The predictor accepts a list or tuple containing
exactly 20 consecutive sensor readings.

Every reading must contain:

| Field | Description |
|---|---|
| device_id | Device identifier |
| sensor_id | Sensor identifier |
| sensor_type | Supported sensor type |
| timestamp | Unix seconds or parseable datetime |
| value | Finite numerical sensor reading |
| unit | Required measurement unit |

Optional field:

- simulation_run_id

If simulation_run_id is provided, it must be present
and consistent across all readings.

The 20 readings must:

- Belong to the same device and sensor.
- Use the same sensor type and measurement unit.
- Be ordered from oldest to newest.
- Have one-second sampling intervals.
- Contain no missing required values.
- Contain no duplicate timestamps.
- Contain no non-finite numerical values.

The predictor does not require ground-truth labels,
attack types or attack sequence identifiers.

## 5. Warm-Up and Buffer Management

The integration layer is responsible for maintaining
a rolling buffer for each independent sensor stream.

Recommended buffer identity:

    (device_id, sensor_id, sensor_type)

Include simulation_run_id when applicable.

The buffer must contain exactly 20 valid readings
before the first prediction.

After the first prediction, the oldest reading may
be removed whenever a new consecutive reading arrives.

The buffer must be reset when:

- A sampling gap occurs.
- A simulation run changes.
- The sensor identity changes.
- Measurement units change.

During warm-up, no classification should be produced.

A missing prediction must not be interpreted as normal.

Buffer storage, concurrency and message ordering are
responsibilities of the integration layer.

## 6. Exact Feature Order

1. current_value
2. previous_value
3. value_difference
4. absolute_difference
5. rolling_mean_5
6. rolling_std_5
7. rolling_min_5
8. rolling_max_5
9. rolling_range_5
10. rolling_mean_10
11. rolling_std_10
12. rolling_min_10
13. rolling_max_10
14. rolling_range_10
15. rolling_mean_20
16. rolling_std_20
17. rolling_min_20
18. rolling_max_20
19. rolling_range_20
20. sensor_temperature
21. sensor_pressure
22. sensor_water_flow

## 7. Feature Calculation

The latest reading is included in every rolling window.

- current_value = latest sensor value
- previous_value = preceding sensor value
- value_difference = current_value - previous_value
- absolute_difference = abs(value_difference)
- rolling_mean = arithmetic mean
- rolling_std = population standard deviation (ddof=0)
- rolling_min = minimum value
- rolling_max = maximum value
- rolling_range = rolling_max - rolling_min

The three sensor indicators use one-hot encoding.

No StandardScaler or network preprocessor is required
for the selected sensor Random Forest model.

## 8. Model Configuration

- Estimator: RandomForestClassifier
- Number of estimators: 100
- Class weight: balanced
- Random state: 42
- Maximum features: sqrt
- Parallel jobs: -1
- Expected feature count: 22
- Expected classes: [0, 1]

## 9. Model Artifact

Path:

    backend/app/ai/models/random_forest_sensor_model.pkl

File size:

    11847545 bytes

SHA-256:

    e12a9cf2bbc62114061f24d158aee00f41601fb6e0f8ec3f8ed81de3d13ee9b3

Only trusted model artifacts should be loaded because
joblib serialization can execute code during loading.

## 10. Python Prediction Interface

Example from the repository root:

```python
from backend.app.ai.sensor_predictor import (
    SensorAnomalyPredictor,
)

predictor = SensorAnomalyPredictor()

readings = [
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

result = predictor.predict(readings)
print(result)
```

When the backend directory is the application root,
the equivalent import is:

```python
from app.ai.sensor_predictor import (
    SensorAnomalyPredictor,
)
```

The predictor should be instantiated once per application
process and reused rather than loading the model for
every sensor reading.

## 11. Output Contract

Example response structure:

```json
{
    "prediction": 0,
    "label": "normal",
    "confidence": 0.98
}
```

This is an illustrative response structure, not a
guaranteed result for the preceding example input.

Output fields:

- prediction: integer, either 0 or 1
- label: normal or attack
- confidence: predicted class probability rounded
  to four decimal places

Confidence is not a calibrated guarantee of correctness.

The model performs binary classification only.
It does not identify the specific anomaly category.

## 12. Error Handling

The predictor rejects tested invalid input conditions
using ValueError.

Examples:

- Incorrect window length.
- Missing required fields.
- Invalid or non-finite readings.
- Unsupported sensor type.
- Incorrect measurement unit.
- Mixed sensor identities.
- Duplicate timestamps.
- Reversed chronological order.
- Sampling gaps.
- Mixed simulation runs.

A missing model artifact raises FileNotFoundError.

Model feature count, feature order and class labels
are checked during initialization.

The integration layer must handle prediction failures
explicitly rather than treating them as normal readings.

## 13. Model Performance

Group-based cross-validation results:

- Mean accuracy: 95.083%
- Mean precision: 96.376%
- Mean recall: 93.787%
- Mean F1-score: 95.054%
- Mean false positive rate: 3.595%

Holdout results:

- Accuracy: 95.154%
- Testing feature rows: 5,943
- Median single prediction latency: 97.215 ms

The single prediction latency excludes feature
extraction, MQTT and other backend operations.

These measurements were obtained on synthetic data
and are not real-world performance guarantees.

## 14. Verification Status

- Model loading: PASS
- Model integrity: PASS
- Saved model prediction verification: PASS
- Feature parity: 18/18 PASS
- Prediction parity: 18/18 PASS
- Sensor predictor tests: 24/24 PASS
- Full backend tests: 40/40 PASS
- Sensor ML tests: 99/99 PASS
- Sensor ML subtests: 9/9 PASS

Live MQTT integration: Pending.
API integration: Pending.
Database persistence: Pending.
End-to-end validation: Pending.

## 15. Integration Responsibilities

### AI and ML — Zaid

- Model artifact and feature specification.
- Sensor feature extraction.
- Prediction interface.
- Model evaluation and reproducibility.
- Predictor verification and unit tests.

### Backend — Qusai

Proposed integration responsibilities:

- Sensor message validation.
- Rolling buffer management.
- Predictor initialization and invocation.
- Prediction error handling.
- API integration.
- Database persistence and alert handling.

### IoT Simulation — Laith

Proposed integration responsibilities:

- Consistent sensor identifiers.
- Supported sensor types and units.
- One-second sampling intervals.
- Valid timestamps and chronological readings.
- Simulation run boundaries where applicable.

Final integration behavior should be coordinated
with the backend and simulator owners.

## 16. Integration Constraints

- Keep sensor and network detection pipelines separate.
- Do not use the network preprocessor for sensor data.
- Do not mix readings from different sensor streams.
- Do not classify incomplete warm-up windows.
- Do not introduce telemetry contract changes without
  team agreement.
- Do not use labels or anomaly metadata as model inputs.
- Do not silently classify invalid input as normal.
- Do not claim end-to-end integration before testing.

## 17. Known Limitations

- The model was trained on synthetic data.
- Only five simulation runs were evaluated.
- Gradual drift detection remains a significant weakness.
- The current predictor expects strictly consecutive
  one-second readings.
- Live buffering and concurrency are not implemented
  inside the predictor.
- The model does not distinguish attack subcategories.
- Live integration latency has not been measured.
- Real-world generalization has not been established.

## 18. Final Status

The sensor model and internal prediction interface
are implemented and verified for controlled prototype
integration.

The next stage is coordinated MQTT, backend, API
and database integration followed by end-to-end testing.
