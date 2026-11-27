# Q-IoT Sentinel — Synthetic Sensor Dataset

## Overview

This dataset supports the IoT Sensor Anomaly Detection pipeline independently of the Network Traffic Attack Detection pipeline.

## Dataset Specifications

- Total records: 30,000
- Normal records: 15,000
- Anomalous records: 15,000
- Sensor types: Temperature, Pressure, Water Flow
- Sampling interval: 1 second
- Random seed: 42
- Format: CSV
- Number of columns: 8

## Dataset Schema

| Field | Description |
|---|---|
| device_id | Device identifier |
| sensor_id | Sensor identifier |
| sensor_type | Sensor category |
| value | Simulated sensor reading |
| unit | Measurement unit |
| timestamp | Simulated Unix timestamp |
| ground_truth_label | normal or attack |
| attack_type | Anomaly category; empty for normal records |

## Anomaly Scenarios

- Spike
- Sudden Drop
- Sensor Manipulation
- Stuck Sensor
- Gradual Drift
- Excessive Noise

## Generation

`python iot_simulation/dataset/generate_dataset.py`

## Validation

`python iot_simulation/dataset/validate_dataset.py`

## Test Results

- Record count validation: PASSED
- Schema validation: PASSED
- Device validation: PASSED
- Timestamp validation: PASSED
- Label validation: PASSED
- Normal value validation: PASSED
- Anomaly coverage: PASSED
- SHA-256 reproducibility comparison: PASSED

## Limitations

The dataset contains synthetic observations, not real industrial measurements. Anomaly parameters and sampling intervals are provisional. Class balance and scenario scheduling may introduce artificial patterns.

Ground-truth labels and attack types must not be used as model input features. Evaluation should use chronological or independent simulation splits to reduce data leakage.

The dataset is pending ML team review.

## Compatibility

The existing v0.2 MQTT telemetry implementation remains unchanged. Dataset labels are stored separately from live telemetry. The v0.3 message_id field is pending contract approval.