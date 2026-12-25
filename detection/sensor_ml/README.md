
# Q-IoT Sentinel — Sensor Anomaly Detection

**Author:** Zaid Kanaan  
**Role:** AI & Quantum Machine Learning Research Engineer  
**Created:** December 18, 2026  
**Last Updated:** December 25, 2026  
**Status:** Classical ML training and evaluation pipeline implemented and smoke-tested. Research evaluation pending revised Dataset V2.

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

The synthetic dataset includes six anomaly categories:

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
    train_sensor_models.py
    cross_validate_sensor_models.py
    benchmark_resources.py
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

The original dataset is suitable for preliminary feature extraction testing but has not been approved for final model evaluation.

## 6. Revised Dataset Requirements

| Column | Purpose |
|---|---|
| device_id | Device identifier |
| sensor_id | Sensor identifier |
| sensor_type | Sensor category |
| timestamp | Reading timestamp |
| value | Numerical sensor reading |
| unit | Measurement unit |
| ground_truth_label | Normal or attack classification label |
| attack_type | Required for attack records only |
| sequence_id | Required for attack records only |
| simulation_run_id | Required for all records |

The revised dataset should include:

- Independent simulation runs.
- Improved temporal class distribution.
- Realistic anomaly scenarios.
- Consistent measurement units.
- Reproducible dataset generation.
- Documented validation results.
- Dataset checksum for integrity verification.

The current preparation pipeline requires at least five simulation runs.

This is a preliminary implementation requirement, not a guarantee of sufficient statistical coverage.

Dataset V2 has not yet been independently validated by the AI/ML pipeline.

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

No future readings are used.

## 8. Original Dataset Feature Extraction Results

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

Feature windows restart after sampling gaps.

No model training was performed on the original dataset during this test.

## 9. Data Leakage Prevention

The implemented pipeline includes the following safeguards:

- Raw readings are split before feature extraction.
- Simulation runs are assigned exclusively to training or testing within each split.
- Attack sequence identifiers are evaluated within their simulation run.
- Normal records may have missing sequence identifiers.
- Rolling features do not use future readings.
- Sensor streams and simulation runs are processed independently.
- Feature windows restart after sampling gaps.
- Ground-truth labels and anomaly categories are excluded from model inputs.
- Device identifiers, sensor identifiers, timestamps, sequence identifiers, and simulation run identifiers are excluded from model inputs.
- Identical feature vectors across partitions are reported for investigation.
- SVM preprocessing is fitted exclusively on training data.
- Fresh models are created for each cross-validation fold.

These safeguards reduce leakage risks but do not independently establish that the source simulation runs are genuinely independent.

## 10. Group-Based Holdout Methodology

The current implementation uses:

- Method: GroupShuffleSplit
- Group: simulation_run_id
- Target training proportion: 80%
- Target testing proportion: 20%
- Random state: 42
- Maximum candidate splits: 100

The pipeline checks:

- Class coverage.
- Sensor coverage.
- Simulation run overlap.
- Attack sequence overlap.
- Feature consistency.
- Numerical integrity.
- Identical feature-vector overlap.

The target proportions apply to simulation groups rather than guaranteeing an exact record-level split.

Feature extraction is performed separately for training and testing.

## 11. Classical Machine Learning Models

### Random Forest

| Parameter | Value |
|---|---|
| Algorithm | RandomForestClassifier |
| n_estimators | 100 |
| class_weight | balanced |
| random_state | 42 |
| n_jobs | -1 |
| Input features | 22 |

Random Forest receives the extracted numerical features without additional feature scaling.

### Support Vector Machine

| Parameter | Value |
|---|---|
| Algorithm | SVC |
| Kernel | RBF |
| C | 1.0 |
| gamma | scale |
| class_weight | balanced |
| random_state | 42 |
| Preprocessing | StandardScaler |
| Input features | 22 |

StandardScaler and SVC are combined within a scikit-learn Pipeline.

The scaler is fitted exclusively on the training partition.

Both models use the same training and testing samples within each evaluation split.

The current model configurations are fixed baseline configurations. Hyperparameter optimization has not been performed.

## 12. Model Training and Evaluation

The train_sensor_models.py script performs:

1. Dataset loading and validation.
2. Group-based training and testing separation.
3. Independent feature extraction.
4. Leakage checks.
5. Random Forest training.
6. SVM training.
7. Classification evaluation.
8. Training time measurement.
9. Batch and single-sample inference benchmarking.
10. Model artifact serialization.
11. JSON results generation.

### Classification Metrics

- Accuracy.
- Balanced accuracy.
- Precision.
- Recall.
- F1-score.
- False positive rate.
- Confusion matrix.
- Classification report.

Attack / Anomaly is the positive class.

Confusion matrix ordering:

```text
[[TN, FP],
 [FN, TP]]
```

### Timing Measurements

- Training execution time.
- Median batch inference time across five repetitions.
- Average batch inference time per sample.
- Median single-sample inference latency across up to 100 samples.

Inference measurements include fitted model preprocessing where applicable.

Feature extraction, MQTT communication, database operations, and API latency are excluded.

## 13. Group Cross-Validation

The cross_validate_sensor_models.py script implements LeaveOneGroupOut cross-validation.

Each simulation run is used as the testing partition exactly once.

All remaining simulation runs are used for training.

For a dataset containing five simulation runs:

| Fold | Training Runs | Testing Run |
|---|---|---|
| 1 | 2, 3, 4, 5 | 1 |
| 2 | 1, 3, 4, 5 | 2 |
| 3 | 1, 2, 4, 5 | 3 |
| 4 | 1, 2, 3, 5 | 4 |
| 5 | 1, 2, 3, 4 | 5 |

Each fold includes:

- Independent training and testing feature extraction.
- Simulation run isolation checks.
- Attack sequence isolation checks.
- Class and sensor coverage checks.
- Fresh Random Forest and SVM models.
- Classification and timing measurements.

The final report includes:

- Individual fold results.
- Mean metric values.
- Sample standard deviation.
- Minimum and maximum metric values.
- Combined confusion matrices.
- Verification that every run was tested exactly once.

This evaluation is exploratory.

If all simulation runs are used for model comparison or selection, the group-based holdout from the same dataset must not subsequently be described as an independent final evaluation.

Additional independent simulation runs or external data would be required for stronger generalization claims.

## 14. Resource Benchmarking

The benchmark_resources.py script measures computational resource consumption during training and inference.

### Benchmark Configuration

| Setting | Value |
|---|---|
| Repetitions per model | 3 |
| Minimum inference duration per repetition | 5 seconds |
| Memory sampling interval | 10 milliseconds |
| Training models | Fresh model per repetition |
| Resource measurement library | psutil |

### Measured Resources

- Execution time.
- Process CPU time.
- Process CPU utilization.
- Normalized CPU utilization.
- Baseline resident memory.
- Peak sampled resident memory.
- Additional sampled resident memory.
- Prediction throughput.
- Average batch inference time.
- Average inference time per prediction.

CPU utilization can exceed 100% when multiple logical CPU cores are used.

Normalized CPU utilization is calculated relative to the available logical CPU count.

Memory measurements represent process-wide Resident Set Size (RSS), rather than isolated model memory.

The benchmark reports median, mean, sample standard deviation, minimum, and maximum values.

### Benchmark Limitations

- Short memory peaks may be missed.
- Short CPU measurements may have limited resolution.
- Models are benchmarked within the same Python process.
- Memory allocator behavior can affect subsequent measurements.
- Resource monitoring introduces measurement overhead.
- Feature extraction and communication latency are excluded.
- Results depend on hardware and system load.

## 15. Automated Testing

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

Latest execution date: December 25, 2026.

Execution time: 1.809 seconds.

| Test Suite | Passed | Failed |
|---|---:|---:|
| Feature extraction | 15 | 0 |
| Data preparation | 21 | 0 |
| Total | 36 | 0 |

The training, cross-validation, and resource benchmarking scripts were additionally tested through separate functional smoke tests.

The 36 automated tests do not constitute dedicated unit test coverage for all three new scripts.

## 16. Functional Smoke Testing

IMPORTANT: The results in this section were obtained using a controlled synthetic test fixture, not Dataset V2.

These results verify software functionality and must not be presented as research model performance.

### Smoke-Test Dataset

| Property | Value |
|---|---:|
| Total records | 3,000 |
| Simulation runs | 10 |
| Normal records | 2,100 |
| Attack records | 900 |
| Sensor types | 3 |
| Anomaly scenarios | 1 |
| Extracted features | 22 |

The fixture contains a simplified spike anomaly scenario.

### Holdout Split

| Property | Training | Testing |
|---|---:|---:|
| Simulation runs | 8 | 2 |
| Raw records | 2,400 | 600 |
| Warm-up records removed | 456 | 114 |
| Remaining samples | 1,944 | 486 |
| Normal samples | 1,224 | 306 |
| Attack samples | 720 | 180 |

Leakage diagnostics:

- Simulation run overlap: 0
- Attack sequence overlap: 0
- Identical feature-vector groups: 0

### Holdout Classification Results

| Metric | Random Forest | SVM |
|---|---:|---:|
| Accuracy | 1.000000 | 0.983539 |
| Balanced accuracy | 1.000000 | 0.986928 |
| Precision | 1.000000 | 0.957447 |
| Recall | 1.000000 | 1.000000 |
| F1-score | 1.000000 | 0.978261 |
| False positive rate | 0.000000 | 0.026144 |

Random Forest confusion matrix:

```text
[[306,   0],
 [  0, 180]]
```

SVM confusion matrix:

```text
[[298,   8],
 [  0, 180]]
```

### Model Serialization Verification

Both models were saved and successfully reloaded using joblib.

| Verification | Random Forest | SVM |
|---|---|---|
| Model loading | PASS | PASS |
| Feature compatibility | PASS | PASS |
| Accuracy reproduction | PASS | PASS |
| Confusion matrix reproduction | PASS | PASS |

These checks confirm artifact usability under the tested conditions.

They do not establish backend integration or production readiness.

### Cross-Validation Smoke-Test Results

Ten folds were completed, resulting in twenty model training operations.

Each fold contained nine training runs and one testing run.

| Metric | Random Forest | SVM |
|---|---:|---:|
| Mean accuracy | 1.000000 | 0.986420 |
| Accuracy standard deviation | 0.000000 | 0.001988 |
| Mean balanced accuracy | 1.000000 | 0.989216 |
| Mean precision | 1.000000 | 0.964653 |
| Mean recall | 1.000000 | 1.000000 |
| Mean F1-score | 1.000000 | 0.982003 |
| Mean false positive rate | 0.000000 | 0.021569 |
| Mean training time (s) | 0.444847 | 0.123713 |
| Mean batch inference time (s) | 0.074075 | 0.020470 |

Combined Random Forest confusion matrix:

```text
[[1530,   0],
 [   0, 900]]
```

Combined SVM confusion matrix:

```text
[[1497,  33],
 [   0, 900]]
```

Run coverage verification: PASS.

### Resource Benchmark Smoke-Test Results

The following values represent medians across three repetitions.

#### Training

| Metric | Random Forest | SVM |
|---|---:|---:|
| Execution time (s) | 0.828380 | 0.141954 |
| CPU utilization (%) | 168.278690 | 99.063432 |
| Normalized CPU (%) | 42.069673 | 24.765858 |
| Peak sampled RSS (MiB) | 149.000000 | 152.894531 |
| Additional sampled RSS (MiB) | 0.558594 | 3.218750 |

#### Inference

| Metric | Random Forest | SVM |
|---|---:|---:|
| Normalized CPU (%) | 25.995031 | 24.954424 |
| Peak sampled RSS (MiB) | 148.992188 | 149.187500 |
| Additional sampled RSS (MiB) | 0.210938 | 0.179688 |
| Predictions per second | 4414.631966 | 12496.448906 |
| Average batch time (ms) | 110.088452 | 38.891048 |
| Average time per prediction (ms) | 0.226519 | 0.080023 |

All three resource benchmark repetitions completed successfully for both models.

The smoke-test results must not be used to select the final research model.

## 17. Execution Instructions

Run the following commands from the repository root using the classical ML Python environment.

The dataset paths below are examples.

Dataset V2 must be received and independently validated before research training.

### Inspect Dataset

```bash
python detection/sensor_ml/inspect_sensor_dataset.py data/raw/sensor_dataset_v2.csv
```

### Extract Features

```bash
python detection/sensor_ml/extract_sensor_features.py data/raw/sensor_dataset_v2.csv
```

### Prepare Training and Testing Data

```bash
python detection/sensor_ml/prepare_sensor_data.py data/raw/sensor_dataset_v2.csv
```

### Train and Evaluate Models

```bash
python detection/sensor_ml/train_sensor_models.py data/raw/sensor_dataset_v2.csv
```

### Run Group Cross-Validation

```bash
python detection/sensor_ml/cross_validate_sensor_models.py data/raw/sensor_dataset_v2.csv
```

### Benchmark Computational Resources

```bash
python detection/sensor_ml/benchmark_resources.py data/raw/sensor_dataset_v2.csv
```

### Run Automated Tests

```bash
python -m unittest discover -s detection/sensor_ml -p "test_*.py" -v
```

### Check Script Syntax

```bash
python -m py_compile detection/sensor_ml/train_sensor_models.py detection/sensor_ml/cross_validate_sensor_models.py detection/sensor_ml/benchmark_resources.py
```

## 18. Generated Artifacts

The default output directory is:

```text
data/raw/sensor_ml_outputs/
```

Generated files:

```text
random_forest_sensor_model.pkl
svm_sensor_model.pkl
sensor_model_results.json
sensor_cross_validation_results.json
sensor_resource_results.json
```

The SVM artifact includes its fitted StandardScaler.

Dataset hashes, model settings where applicable, environment information, and evaluation results are recorded in JSON output files.

Recording a dataset checksum does not independently verify its integrity against a trusted source checksum.

The default output filenames may overwrite previous experiment outputs. Preserve important results before repeating experiments.

Raw datasets and preliminary model artifacts are not intended to be committed to the repository.

Smoke-test artifacts were generated in a temporary local directory and are not research deliverables.

Only trusted joblib artifacts should be loaded.

## 19. Development Environment

| Component | Version |
|---|---|
| Operating system | Windows 10 |
| Python | 3.13.5 |
| pandas | 3.1.1 |
| scikit-learn | 1.9.1 |
| NumPy | Required |
| joblib | 1.6.0 |
| psutil | 7.2.2 |
| Testing framework | unittest |

The evaluation scripts record relevant runtime environment information in their JSON results.

Cross-platform execution has not yet been verified.

## 20. Current Limitations

- Dataset V2 has not yet been independently inspected and validated.
- Simulation run independence remains to be verified.
- Smoke-test data contains only a simplified anomaly scenario.
- Research classification effectiveness has not been established.
- Per-sensor and per-anomaly performance breakdowns are pending.
- Measurement units are checked within streams but are not fully validated against canonical units across all runs.
- The selected rolling window sizes have not been optimized.
- Dedicated automated tests for all training and evaluation functions remain pending.
- Resource measurements are hardware-dependent.
- No independent external validation dataset has been evaluated.
- Real-time sensor inference is not implemented.
- Backend predictor integration is pending.
- Probability calibration and confidence reporting are not implemented for the sensor models.
- No sensor-based quantum machine learning results are currently available.

## 21. Remaining Research Tasks

1. Receive Dataset V2 and its generation documentation.
2. Verify the dataset checksum against the supplied reference.
3. Inspect dataset structure, labels, units, and numerical integrity.
4. Validate simulation runs and anomaly sequence metadata.
5. Inspect temporal class distribution and anomaly coverage.
6. Execute group-based holdout experiments.
7. Execute LeaveOneGroupOut cross-validation.
8. Evaluate per-sensor and per-anomaly performance.
9. Benchmark training and inference resources.
10. Compare model effectiveness and computational costs.
11. Document research limitations and model selection rationale.
12. Generate approved sensor model artifacts.
13. Define the real-time sensor prediction interface.
14. Coordinate backend integration with the responsible team member.
15. Complete the final research report.

## 22. Project Status

### Completed Implementation

- [x] Original dataset inspection
- [x] Dataset limitation identification
- [x] Sensor feature extraction
- [x] Group-based data preparation
- [x] Data leakage safeguards
- [x] Feature extraction testing
- [x] Data preparation testing
- [x] Random Forest training script
- [x] SVM training script
- [x] Classification evaluation script
- [x] Model artifact generation functionality
- [x] Model reloading verification
- [x] Group cross-validation script
- [x] CPU and RAM benchmarking script
- [x] Functional smoke testing
- [x] Preliminary implementation documentation

### Pending Research and Integration

- [ ] Dataset V2 receipt and independent validation
- [ ] Research model training
- [ ] Research model evaluation and comparison
- [ ] Per-sensor and per-anomaly evaluation
- [ ] Research resource benchmarking
- [ ] Final model selection
- [ ] Approved model artifact generation
- [ ] Sensor prediction interface
- [ ] Backend predictor integration
- [ ] Final research report

## 23. Conclusion

The preliminary Sensor Anomaly Detection machine learning pipeline has been implemented and functionally tested.

All 36 existing automated tests passed on December 25, 2026.

Random Forest and SVM training, classification evaluation, model serialization, model reloading, group cross-validation, and computational resource benchmarking completed successfully using a controlled synthetic smoke-test dataset.

The current implementation provides a reproducible foundation for subsequent sensor anomaly detection experiments.

No research performance conclusions are claimed from the smoke-test results.

Research training, model selection, and final evaluation remain pending until Dataset V2 is received and independently validated.



---

## Detailed Sensor and Anomaly Evaluation

### Overview

The sensor ML pipeline now supports detailed evaluation
in addition to overall binary classification metrics.

The evaluation is integrated into both:

- Group-based holdout evaluation.
- Leave-One-Group-Out cross-validation.

### New Files

- `evaluate_sensor_breakdown.py`
- `test_evaluate_sensor_breakdown.py`
- `test_evaluation_alignment.py`

### Updated Files

- `train_sensor_models.py`
- `cross_validate_sensor_models.py`

### Evaluation Levels

The detailed evaluation includes four sections:

1. `overall`
   - Overall binary classification metrics.

2. `per_sensor`
   - Temperature.
   - Pressure.
   - Water flow.
   - Classification metrics and confusion matrices.
   - Normal and attack sample counts.

3. `per_anomaly`
   - Total attack samples.
   - Detected attack samples.
   - Missed attack samples.
   - Detection rate.
   - Miss rate.

4. `per_sensor_anomaly`
   - Detection performance for each observed anomaly
     category within each sensor type.

Anomaly detection rates are calculated at the individual
reading level, not at the attack episode level.

### Evaluation Alignment

Before detailed evaluation, the pipeline verifies:

- Equal sample counts.
- Unique evaluation indices.
- Matching feature, label, and metadata indices.
- Exact feature value consistency.
- Ground-truth label consistency.

Invalid alignment raises an exception.

### Missing Classes and Samples

Undefined per-sensor metrics are represented as null
where applicable.

Sensor-anomaly combinations without samples have null
detection and miss rates.

Anomaly categories absent from the entire evaluation
set are not automatically listed.

Single-class evaluation may produce scikit-learn
warnings. These warnings require appropriate metric
interpretation.

### Functional Verification

The updated pipeline was tested using a temporary
synthetic smoke-test dataset.

Verification results:

- Holdout evaluation: PASS.
- Cross-validation: 10/10 folds completed.
- Model evaluations: 20/20 completed.
- Run coverage verification: PASS.
- Detailed evaluation section verification: PASS.
- Evaluation alignment checks: PASS.

### Unit Testing

| Test category | Passed |
|---|---:|
| Sensor feature extraction | 15 |
| Sensor data preparation | 21 |
| Detailed sensor evaluation | 22 |
| Evaluation alignment | 12 |
| Total | 70 |

All 70 unit tests passed together.

Test execution time: 7.348 seconds.

Run the complete test suite from the repository root:

```bash
python -m unittest discover -s detection/sensor_ml -p "test_*.py" -v
```

### Output Integration

Detailed results are included under the
`detailed_evaluation` key in:

- `sensor_model_results.json`
- `sensor_cross_validation_results.json`

Cross-validation stores detailed evaluation results
separately for every model in every fold.

### Limitations and Remaining Work

- Current verification uses temporary smoke-test data.
- The smoke-test dataset contains only a simple spike
  anomaly scenario.
- The results do not represent final research performance.
- Dataset V2 has not yet been independently verified
  or used for research model training.
- Pooled detailed metrics across all cross-validation
  folds are not yet implemented.
- Attack episode-level detection and detection delay
  evaluation are not yet implemented.
- Generalization to real industrial sensor environments
  has not been established.
- Final model selection and backend integration remain
  pending.

### Status

Detailed evaluation implementation: COMPLETED.

Functional verification: PASSED.

Unit testing: 70/70 PASSED.

Dataset V2 research evaluation: PENDING.

Last updated: 2026-12-25.


## Pooled Detailed Cross-Validation Evaluation

The sensor ML pipeline supports automatic aggregation
of detailed evaluation results across cross-validation folds.

### Implementation

- `aggregate_sensor_results.py`
- `test_aggregate_sensor_results.py`
- Integration with `cross_validate_sensor_models.py`

### Aggregation Method

Confusion matrices and anomaly sample counts are summed
across all testing folds before calculating pooled metrics.

This avoids relying solely on unweighted averages when
fold sizes differ.

The original fold-level mean and standard deviation
remain available in the cross-validation summary.

### Evaluation Outputs

The `pooled_detailed_evaluation` JSON section contains:

- Overall classification metrics.
- Per-sensor classification metrics.
- Per-anomaly detection and miss rates.
- Per-sensor and per-anomaly results.
- Combined confusion matrices.
- Consistency verification.

Undefined metrics are represented as null.

### Consistency Checks

- No repeated testing simulation runs.
- Matching overall confusion matrices.
- Matching sensor-level confusion matrices.
- Consistent anomaly sample counts.
- Consistent model names across folds.

### Testing Status

All 29 new aggregation unit tests passed.

The complete sensor ML test suite passed:

- Feature extraction: 15 tests.
- Data preparation: 21 tests.
- Detailed evaluation: 22 tests.
- Evaluation alignment: 12 tests.
- Pooled evaluation: 29 tests.

Total: 99 passed tests.

### Integration Smoke Test

The temporary synthetic test dataset was evaluated using
10 Leave-One-Group-Out cross-validation folds.

Both models were evaluated on 2,430 eligible test samples:

- Normal samples: 1,530.
- Attack samples: 900.

| Metric | Random Forest | SVM |
|---|---:|---:|
| Accuracy | 100% | 98.64% |
| Precision | 100% | 96.46% |
| Recall | 100% | 100% |
| F1-score | 100% | 98.20% |
| False positive rate | 0% | 2.16% |
| False positives | 0 | 33 |
| False negatives | 0 | 0 |

All 33 SVM false positives occurred in pressure sensor
samples.

Automatic aggregation and saved JSON verification passed.

### Limitations

These results are functional smoke-test results only.

The temporary dataset contains a simplified spike scenario
and does not represent the complete V2 sensor dataset.

Anomaly detection rates are calculated at the reading
level, not the attack episode level.

Attack episode detection and detection delay are not
implemented in this evaluation.

Final research evaluation and model selection remain
pending until Dataset V2 is received and independently
validated.
