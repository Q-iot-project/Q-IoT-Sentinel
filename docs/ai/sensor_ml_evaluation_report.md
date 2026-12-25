
# Q-IoT Sentinel — Sensor ML Evaluation Report

## 1. Project Information

- Project: Q-IoT Sentinel
- Author: Zaid Kanaan
- Role: AI & Quantum Machine Learning Research Engineer
- Evaluation date: December 25–26, 2026
- Pipeline: Industrial IoT Sensor Anomaly Detection
- Classification task: Binary classification
- Normal = 0
- Attack = 1

## 2. Objective

The objective is to evaluate classical machine learning
models for detecting anomalous industrial IoT sensor
readings using a reproducible synthetic dataset.

This pipeline is independent of the network traffic
intrusion detection pipeline.

## 3. Dataset Source

- Dataset: Synthetic Sensor Dataset V2
- Source branch: feature/synthetic-dataset-v2
- Source commit: 8286ac6b34975b17b8af7ae48fc295fd86d0476a
- Source path: iot_simulation/dataset/sensor_dataset.csv
- Total records: 30,000
- Normal records: 15,000
- Attack records: 15,000
- Simulation runs: 5
- Simulation seeds: 42, 43, 44, 45, 46
- Sampling interval: 1 second
- Sensor types: temperature, pressure, water-flow

Dataset SHA-256 with CRLF line endings:

0cc86cd3f0ec78f2f2713dee06de1638993f3aa789600e1df235cbcc188d771e

Git-extracted LF version SHA-256:

bffaeb20c5f857462fff742c49af717b5f190bfbc1ad560a3b1efcdc383567a6

The extracted dataset was normalized to CRLF without
changing its data values. The expected checksum was
successfully reproduced.

Independent dataset regeneration using Python 3.13.5
produced the expected CRLF checksum.

## 4. Dataset Validation

Independent validation confirmed:

- 30,000 records and 10 columns.
- No exact duplicate records.
- No invalid or non-finite sensor readings.
- Five simulation runs.
- Three sensor types.
- Six anomaly categories.
- 317 attack sequences.
- Observed attack sequence lengths: 11–80 readings.
- Complete anomaly coverage across sensor types and runs:
  90/90 combinations.
- Consistent one-second sampling intervals.
- No duplicate timestamps within sensor streams.
- All normal readings within configured normal ranges.
- Both classes present in all inspected temporal bins.
- Temporal attack proportions ranged from 26.5% to 75.5%.

Missing attack_type and sequence_id values in normal
records are intentional.

Negative anomalous readings were retained because they
represent simulated abnormal measurements, including
reverse-flow scenarios.

## 5. Anomaly Distribution

| Anomaly | Records |
|---|---:|
| Excessive noise | 2934 |
| Stuck sensor | 2841 |
| Spike | 2800 |
| Sensor manipulation | 2186 |
| Gradual drift | 2140 |
| Sudden drop | 2099 |
| Total | 15000 |

## 6. Feature Engineering

The feature extraction pipeline uses only current and
historical sensor readings.

A total of 22 numerical features are extracted:

- Current value.
- Previous value.
- Signed and absolute differences.
- Rolling mean, population standard deviation, minimum,
  maximum and range for windows of 5, 10 and 20 readings.
- Three one-hot encoded sensor type indicators.

The first 19 readings of each continuous sensor stream
are excluded as warm-up records.

Windows are reset when sampling gaps occur.

Labels, attack types, sequence identifiers, simulation
run identifiers and timestamps are not direct predictive
features.

## 7. Data Splitting and Leakage Prevention

The dataset is split by simulation_run_id before
feature extraction.

Random state: 42.

### Holdout split

| Property | Training | Testing |
|---|---:|---:|
| Simulation runs | 4 | 1 |
| Raw records | 24000 | 6000 |
| Warm-up records removed | 228 | 57 |
| Final feature rows | 23772 | 5943 |
| Normal rows | 11772 | 2943 |
| Attack rows | 12000 | 3000 |
| Features | 22 | 22 |

Verified overlap:

- Simulation runs: 0
- Attack sequences: 0
- Identical feature-vector groups: 0

Feature extraction was performed independently for
training and testing data.

## 8. Model Configuration

### Random Forest

- Estimator: RandomForestClassifier
- Number of trees: 100
- Class weight: balanced
- Random state: 42
- Criterion: gini
- Maximum features: sqrt
- Maximum depth: None
- Parallel jobs: -1

No feature scaling is applied to Random Forest.

### Support Vector Machine

- Estimator: SVC
- Kernel: RBF
- C: 1.0
- Gamma: scale
- Class weight: balanced
- Random state: 42
- Preprocessing: StandardScaler

The scaler is fitted only on training data.

## 9. Holdout Evaluation

| Metric | Random Forest | SVM |
|---|---:|---:|
| Accuracy | 95.154% | 84.873% |
| Balanced accuracy | 95.161% | 84.972% |
| Precision | 95.904% | 94.157% |
| Recall | 94.433% | 74.667% |
| F1-score | 95.163% | 83.287% |
| False positive rate | 4.112% | 4.723% |
| Training time (s) | 3.014 | 26.299 |
| Batch inference time (s) | 0.0911 | 9.0637 |
| Median single prediction (ms) | 97.215 | 2.876 |

Confusion matrices use the class order [0, 1].

Random Forest:

    [[2822, 121],
     [167, 2833]]

SVM:

    [[2804, 139],
     [760, 2240]]

Inference timings exclude feature extraction,
network communication and database operations.

## 10. Group-Based Cross-Validation

Leave-One-Group-Out cross-validation was performed
using simulation_run_id.

- Number of folds: 5
- Models evaluated per fold: 2
- Total model fits: 10
- Training feature rows per fold: 23,772
- Testing feature rows per fold: 5,943

Every simulation run was used as a testing group
exactly once.

Results are reported as mean ± sample standard deviation.

| Metric | Random Forest | SVM |
|---|---:|---:|
| Accuracy | 95.083 ± 1.435% | 83.062 ± 1.718% |
| Balanced accuracy | 95.096 ± 1.428% | 83.187 ± 1.704% |
| Precision | 96.376 ± 1.060% | 94.966 ± 1.293% |
| Recall | 93.787 ± 2.295% | 70.167 ± 3.197% |
| F1-score | 95.054 ± 1.496% | 80.674 ± 2.275% |
| False positive rate | 3.595 ± 1.049% | 3.792 ± 0.978% |
| Training time (s) | 3.203 ± 1.187 | 24.387 ± 6.938 |
| Batch inference time (s) | 0.119 ± 0.031 | 9.988 ± 2.475 |

## 11. Pooled Cross-Validation Results

Total evaluated feature rows: 29,715.

- Normal: 14,715
- Attack: 15,000

Random Forest confusion matrix:

    [[14186, 529],
     [932, 14068]]

SVM confusion matrix:

    [[14157, 558],
     [4475, 10525]]

Random Forest reduced false negatives by approximately
79.17% relative to SVM in this evaluation.

Pooled F1-scores:

- Random Forest: 95.064%
- SVM: 80.704%

Pooled metrics and mean fold metrics are reported
separately because they use different aggregation methods.

## 12. Per-Sensor Evaluation

Pooled cross-validation accuracy and recall:

| Sensor | RF Accuracy | RF Recall | SVM Accuracy | SVM Recall |
|---|---:|---:|---:|---:|
| Temperature | 94.93% | 92.58% | 83.46% | 69.98% |
| Pressure | 94.55% | 93.34% | 71.75% | 48.92% |
| Water flow | 95.77% | 95.44% | 93.97% | 91.60% |

## 13. Per-Anomaly Evaluation

Pooled reading-level detection rates:

| Anomaly | Total | RF Detected | RF Rate | SVM Detected | SVM Rate |
|---|---:|---:|---:|---:|---:|
| Excessive noise | 2934 | 2846 | 97.00% | 2779 | 94.72% |
| Gradual drift | 2140 | 1437 | 67.15% | 715 | 33.41% |
| Sensor manipulation | 2186 | 2149 | 98.31% | 1388 | 63.49% |
| Spike | 2800 | 2800 | 100.00% | 2798 | 99.93% |
| Stuck sensor | 2841 | 2738 | 96.37% | 1185 | 41.71% |
| Sudden drop | 2099 | 2098 | 99.95% | 1660 | 79.09% |

Gradual drift is the main weakness of the selected
Random Forest model.

It accounts for 703 of the 932 pooled false negatives,
approximately 75.43%.

These results measure individual readings rather than
complete attack episode detection.

## 14. Resource Benchmarking

Resource measurements were collected using psutil
with three repetitions per model on a system with
four logical CPU cores.

Median results:

| Metric | Random Forest | SVM |
|---|---:|---:|
| Training time (s) | 2.850 | 21.100 |
| Training CPU time (s) | 10.141 | 21.109 |
| Normalized training CPU | 88.94% | 24.99% |
| Additional training RSS (MiB) | 20.09 | 224.91 |
| Normalized inference CPU | 56.90% | 25.06% |
| Additional inference RSS (MiB) | 2.07 | 2.18 |
| Batch throughput (predictions/s) | 51754.80 | 697.66 |
| Average batch time (ms) | 114.83 | 8518.48 |

Random Forest demonstrated higher batch throughput
and lower additional training memory consumption.

SVM demonstrated lower median single-sample prediction
latency in the holdout benchmark.

RSS measurements are process-wide sampled values,
not exact isolated model memory consumption.

The benchmark does not include feature extraction,
MQTT, API or database overhead.

## 15. Model Selection

Random Forest was selected for prototype integration
because of its stronger overall classification results,
higher recall, lower false negative count and higher
batch inference throughput.

SVM is retained as a research comparison model.

The deployed artifact was trained using four simulation
runs and evaluated on the remaining run.

It was not retrained on all five runs.

## 16. Saved Model Verification

Selected artifact:

backend/app/ai/models/random_forest_sensor_model.pkl

File size: 11,847,545 bytes.

SHA-256:

e12a9cf2bbc62114061f24d158aee00f41601fb6e0f8ec3f8ed81de3d13ee9b3

Verification confirmed:

- Successful model loading.
- Correct model configuration.
- Exact feature order.
- Classes [0, 1].
- Matching original and backend artifact checksums.
- Reproduction of the holdout confusion matrix.
- Reproduction of holdout accuracy.

## 17. Predictor Verification

A separate sensor prediction interface was implemented
without modifying the network traffic predictor.

Verification results:

- Feature parity: 18/18 sampled windows passed.
- Prediction parity: 18/18 sampled windows passed.
- Sensor predictor unit tests: 24 passed.
- Full backend test suite: 40 passed.
- Sensor ML test suite: 99 passed.
- Additional sensor ML subtests: 9 passed.

The full backend tests were executed with the repository
root and backend directory included in PYTHONPATH.

The observed library warnings did not cause test failures.

## 18. Reproducibility

Environment:

- Operating system: Windows
- Python: 3.13.5
- Random state: 42
- Machine learning library: scikit-learn
- Data processing: pandas and NumPy
- Model serialization: joblib
- Resource monitoring: psutil

Exact package versions and experiment configurations
are recorded in the generated JSON result files.

Run from the repository root:

    python detection/sensor_ml/inspect_sensor_dataset.py data/raw/sensor_dataset_v2.csv

    python detection/sensor_ml/prepare_sensor_data.py data/raw/sensor_dataset_v2.csv

    python detection/sensor_ml/train_sensor_models.py data/raw/sensor_dataset_v2.csv

    python detection/sensor_ml/cross_validate_sensor_models.py data/raw/sensor_dataset_v2.csv

    python detection/sensor_ml/benchmark_resources.py data/raw/sensor_dataset_v2.csv

    python detection/sensor_ml/verify_sensor_predictor.py

Windows CMD test commands:

    set "PYTHONPATH=%CD%\backend;%CD%"
    python -m pytest backend/tests -q
    python -m pytest detection/sensor_ml -q

## 19. Experiment Result Files

- detection/sensor_ml/results/sensor_model_results.json
- detection/sensor_ml/results/sensor_cross_validation_results.json
- detection/sensor_ml/results/sensor_resource_results.json

## 20. Limitations

- The dataset is synthetic and does not establish
  real-world detection performance.
- Only five simulation runs were evaluated.
- Distinct simulation seeds do not guarantee complete
  statistical independence.
- The dataset has an artificial 50/50 raw class balance.
- Some anomaly patterns contain generator-specific
  characteristics that may simplify classification.
- Gradual drift detection requires further improvement.
- Cross-validation and the holdout evaluation reuse
  simulation runs. The holdout is not an independent
  final test after model selection.
- Results are reading-level rather than episode-level.
- Feature parity was checked on 18 sampled windows,
  not every possible window.
- Confidence values are not calibrated probabilities
  of real-world attack correctness.
- Resource measurements are hardware-dependent.
- No quantum advantage is claimed for this sensor pipeline.
- Live MQTT, API and database integration remain unverified.

## 21. Conclusion

Random Forest achieved approximately 95.08% mean
cross-validation accuracy and 95.05% mean F1-score
on Synthetic Sensor Dataset V2.

It outperformed the evaluated SVM configuration
on the main classification metrics and demonstrated
stronger batch processing performance.

The selected model is suitable for controlled prototype
integration, subject to the documented input contract
and further end-to-end testing.

Future work should prioritize gradual drift detection,
additional independent simulation runs, realistic class
distributions, real-world validation and live integration
testing.
