# Q-IoT Sentinel — Sensor Anomaly Detection

**Author:** Zaid Kanaan
**Role:** AI & Quantum Machine Learning Research Engineer
**Date:** December 18, 2026
**Status:** Data preparation and preliminary testing completed. Model training pending revised dataset.

## 1. Overview

The Sensor Anomaly Detection pipeline aims to detect abnormal behavior in Industrial IoT sensor readings using machine learning.

This pipeline operates separately from the existing Network Traffic Attack Detection pipeline.

The classification task is binary:

- 0: Normal
- 1: Attack / Anomaly

## 2. Supported Sensors

| Sensor | Measurement Unit |
|---|---|
| Temperature | C |
| Pressure | bar |
| Water Flow | L/min |

The initial sampling interval is one second.

## 3. Supported Anomaly Scenarios

The original synthetic dataset includes six anomaly categories:

- Spike
- Sudden drop
- Sensor manipulation
- Stuck sensor
- Gradual drift
- Excessive noise

These categories are retained for analysis but are not used as model input features.

## 4. Directory Structure

```text
detection/sensor_ml/
    README.md
    inspect_sensor_dataset.py
    extract_sensor_features.py
    prepare_sensor_data.py
    test_sensor_features.py
    test_prepare_sensor_data.py
```

## 5. Original Dataset Inspection

The original synthetic dataset was obtained from:

- Branch: feature/synthetic-dataset
- Commit: 866eb3e
- Source: iot_simulation/dataset/sensor_dataset.csv

### Inspection Results

| Property | Result |
|---|---:|
| Total records | 30,000 |
| Original columns | 8 |
| Normal records | 15,000 |
| Attack records | 15,000 |
| Sensor types | 3 |
| Anomaly categories | 6 |
| Duplicate rows | 0 |
| Invalid numerical readings | 0 |
| Negative water-flow readings | 200 |
| Sampling interval | 1 second |

### Identified Limitations

- Missing sequence_id.
- Missing simulation_run_id.
- Temporally imbalanced class distribution.
- Negative water-flow readings require clarification.
- The final 30% of readings for each sensor contains only attack records.
- A chronological 80/20 split produces a test partition containing only attack records.

The original dataset is suitable for preliminary pipeline testing but has not been approved for final model evaluation.

## 6. Revised Dataset Requirements

The current preparation pipeline expects the following columns:

| Column | Purpose |
|---|---|
| device_id | Device identifier |
| sensor_id | Sensor identifier |
| sensor_type | Sensor category |
| timestamp | Reading timestamp |
| value | Numerical sensor reading |
| unit | Measurement unit |
| ground_truth_label | Binary classification label |
| attack_type | Required for attack records only |
| sequence_id | Required for attack records only |
| simulation_run_id | Required for all records |

The revised dataset should include independent simulation runs, improved temporal class distribution, realistic anomaly scenarios, and consistent measurement units.

The current splitting policy requires at least five simulation runs. This is a preliminary implementation requirement, not a guarantee of sufficient statistical coverage.

## 7. Feature Extraction

The pipeline extracts 22 numerical features using current and historical sensor readings.

### Basic Features

1. current_value
2. previous_value
3. value_difference
4. absolute_difference

### Five-Reading Window

5. rolling_mean_5
6. rolling_std_5
7. rolling_min_5
8. rolling_max_5
9. rolling_range_5

### Ten-Reading Window

10. rolling_mean_10
11. rolling_std_10
12. rolling_min_10
13. rolling_max_10
14. rolling_range_10

### Twenty-Reading Window

15. rolling_mean_20
16. rolling_std_20
17. rolling_min_20
18. rolling_max_20
19. rolling_range_20

### Sensor Type Encoding

20. sensor_temperature
21. sensor_pressure
22. sensor_water_flow

Rolling standard deviation uses ddof=0.

Rolling features include the current reading and previous readings within the corresponding window.

## 8. Feature Extraction Results

The feature extraction script was successfully tested using the original synthetic dataset.

| Property | Result |
|---|---:|
| Original records | 30,000 |
| Warm-up records removed | 57 |
| Remaining records | 29,943 |
| Extracted features | 22 |
| Missing feature values | 0 |
| Normal records | 14,943 |
| Attack records | 15,000 |

The first 19 readings of each uninterrupted sensor stream are excluded because the largest feature window requires 20 readings.

No model training was performed during this test.

## 9. Data Leakage Prevention

The implemented preparation pipeline includes the following safeguards:

- Raw readings are split before feature extraction.
- Simulation runs are assigned exclusively to training or testing.
- Attack sequence identifiers are evaluated within their simulation run. Normal records may have missing sequence identifiers.
- Rolling features do not use future readings.
- Sensor streams and simulation runs are processed independently.
- Feature windows restart after sampling gaps.
- Ground-truth labels and anomaly categories are excluded from model inputs.
- Device identifiers, sensor identifiers, timestamps, and sequence identifiers are excluded from model inputs.
- Identical feature vectors across partitions are reported for further investigation.

These safeguards reduce leakage risks but do not independently establish that the source simulation runs are genuinely independent.

## 10. Data Splitting Methodology

The current implementation uses:

- Method: GroupShuffleSplit
- Group: simulation_run_id
- Target training proportion: 80%
- Target testing proportion: 20%
- Random state: 42
- Maximum candidate splits: 100

The pipeline checks class coverage, sensor coverage, simulation run overlap, sequence overlap, feature consistency, and numerical integrity.

The target proportions apply to simulation groups rather than guaranteeing an exact record-level split.

Feature extraction is performed separately for training and testing.

## 11. Automated Testing

### Feature Extraction Tests

15 out of 15 tests passed.

The tests cover:

- Feature dimensions and calculations.
- Rolling window calculations.
- Future information exclusion.
- Sensor isolation.
- Simulation run isolation.
- Sampling gap handling.
- Label independence.
- Invalid input rejection.
- Unlabeled inference data.
- Sensor type encoding.



### Data Preparation Tests

21 out of 21 tests passed.

The tests cover:

- Simulation run isolation.
- Sequence isolation.
- Group splitting proportions.
- Class and sensor coverage.
- Feature dimensions and consistency.
- Numerical integrity.
- Reproducibility.
- Invalid dataset rejection.
- Metadata exclusion.



### Combined Results

Latest combined execution time: 2.052 seconds (December 24, 2026).

| Test Suite | Passed | Failed |
|---|---:|---:|
| Feature extraction | 15 | 0 |
| Data preparation | 21 | 0 |
| Total | 36 | 0 |

The preparation tests use a controlled synthetic fixture containing 3,000 records across ten simulation runs.

These tests validate the implementation under the tested conditions and do not represent model performance results.

## 12. Execution Instructions

Run the following commands from the repository root using the classical ML Python environment.

### Inspect Dataset

```bash
python detection/sensor_ml/inspect_sensor_dataset.py data/raw/sensor_dataset.csv
```

### Extract Features

```bash
python detection/sensor_ml/extract_sensor_features.py data/raw/sensor_dataset.csv
```

### Prepare Training and Testing Data

```bash
python detection/sensor_ml/prepare_sensor_data.py data/raw/sensor_dataset.csv
```

The preparation command requires the revised dataset containing sequence_id and simulation_run_id.

### Run Automated Tests

```bash
python detection/sensor_ml/test_sensor_features.py
```

```bash
python detection/sensor_ml/test_prepare_sensor_data.py
```

## 13. Development Environment

| Component | Version |
|---|---|
| Operating system | Windows |
| Python | 3.13.5 |
| pandas | 3.1.1 |
| scikit-learn | 1.9.1 |
| NumPy | Required |
| Testing framework | unittest |

## 14. Planned Model Training

After receiving and validating the revised dataset, the following classical models are planned:

- Random Forest
- Support Vector Machine

Any fitted preprocessing operations must be learned exclusively from training data.

Model selection and hyperparameter tuning must not use the held-out test partition.

## 15. Planned Evaluation Metrics

- Accuracy
- Precision
- Recall
- F1-score
- Balanced accuracy
- False positive rate
- Confusion matrix
- Training time
- Inference latency
- CPU utilization
- Memory consumption

No sensor classification performance metrics are currently available because model training has not started.

## 16. Current Limitations

- Revised synthetic dataset is pending.
- Simulation run independence has not yet been verified on the revised dataset.
- The selected features and window sizes have not been evaluated for classification effectiveness.
- Per-sensor and per-anomaly evaluation coverage requires further validation.
- Measurement units are checked for consistency within streams but are not yet fully validated against canonical units across all runs.
- Real-time sensor inference and backend integration are not implemented.
- Cross-platform execution has not been verified.
- No sensor-based quantum machine learning results are currently available.

## 17. Project Status

- [x] Original dataset inspection
- [x] Dataset limitation identification
- [x] Sensor feature extraction
- [x] Group-based data preparation
- [x] Feature extraction testing
- [x] Data preparation testing
- [x] Preliminary documentation
- [ ] Revised dataset validation
- [ ] Classical model training
- [ ] Model evaluation and comparison
- [ ] Model artifact generation
- [ ] Backend predictor integration
- [ ] Final research report

## 18. Conclusion

The preliminary Sensor Anomaly Detection data preparation pipeline has been implemented and successfully tested.

All 36 automated tests passed. The pipeline provides causal feature extraction and group-based data separation as foundations for subsequent machine learning experiments.

Final model training and evaluation remain pending until the revised synthetic dataset is received and validated.
