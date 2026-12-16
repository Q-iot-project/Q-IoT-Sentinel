# Q-IoT Sentinel
## Classical Machine Learning Evaluation Report

**Author:** Zaid Kanaan  
**Role:** AI & Quantum Machine Learning Research Engineer  
**Date:** December 16, 2026  
**Status:** Classical Baseline Evaluation Completed

---

## 1. Objective

This report presents the experimental evaluation of two classical machine learning models for Industrial Internet of Things (IIoT) network intrusion detection.

The primary objectives are:

- Establish classical machine learning baselines.
- Evaluate binary attack detection performance.
- Reduce duplicate-related data leakage.
- Measure inference latency and computational resource consumption.
- Establish a reference for future Quantum Machine Learning experiments.

The evaluated models are:

1. Random Forest Classifier.
2. Linear Support Vector Machine (LinearSVC).

## 2. Dataset

The dataset used in this experiment is Edge-IIoTset.

**Dataset file:** `ML-EdgeIIoT-dataset.csv`

| Property | Value |
|---|---:|
| Total records | 157,800 |
| Original columns | 63 |
| Selected numerical features | 42 |
| Normal records | 24,301 |
| Attack records | 133,499 |
| Classification task | Binary |

### Target Labels

- `0`: Normal network traffic.
- `1`: Attack network traffic.

The `Attack_label` column is used as the target variable.

The `Attack_type` column is excluded from model inputs to prevent direct target information leakage.

The dataset is imbalanced, with approximately 84.6% attack records and 15.4% normal records.

## 3. Data Preprocessing

The preprocessing pipeline consists of:

1. Loading the original dataset.
2. Removing target-related columns.
3. Selecting 42 numerical features.
4. Generating feature-row hashes for grouping.
5. Splitting the dataset into training and testing subsets.
6. Applying median imputation using SimpleImputer.
7. Applying feature standardization using StandardScaler.

The preprocessing pipeline is fitted exclusively on the training data and subsequently applied to the testing data.

The exact feature names and input requirements are documented in:

`docs/ai/network-model-specification.md`

## 4. Dataset Splitting and Leakage Control

StratifiedGroupKFold was used with the following configuration:

| Parameter | Value |
|---|---|
| Number of splits | 5 |
| Shuffle | True |
| Random state | 42 |
| Selected fold | First fold |
| Grouping method | Feature-row hashing |

### Dataset Distribution

| Dataset | Total | Normal | Attack |
|---|---:|---:|---:|
| Training | 126,240 | 19,441 | 106,799 |
| Testing | 31,560 | 4,860 | 26,700 |

### Leakage Audit

| Audit | Result |
|---|---:|
| Identical feature rows across training and testing | 0 |
| Feature groups with conflicting labels | 3 |
| Saved preprocessing verification | PASSED |

No identical feature rows were detected across the reconstructed training and testing subsets.

However, this does not eliminate all possible forms of leakage, including correlations between related network sessions, devices, or attack scenarios.

The three feature groups with conflicting labels remain a documented dataset limitation.

## 5. Model Configuration

### 5.1 Random Forest

| Parameter | Value |
|---|---|
| Algorithm | RandomForestClassifier |
| Number of estimators | 100 |
| Random state | 42 |
| Class weight | balanced |
| Parallel processing | n_jobs = -1 |
| Input features | 42 |

### 5.2 Classical SVM

| Parameter | Value |
|---|---|
| Algorithm | LinearSVC |
| C | 1.0 |
| Random state | 42 |
| Class weight | balanced |
| Maximum iterations | 5000 |
| Dual | auto |
| Input features | 42 |

Both models were evaluated using the same reconstructed test subset and saved preprocessing pipeline.

The evaluation reproduced the previously observed classification results without retraining or replacing the saved models.

## 6. Classification Performance

The attack class (label 1) is treated as the positive class.

| Metric | Random Forest | Linear SVM |
|---|---:|---:|
| Accuracy | 99.0653% | 66.9930% |
| Precision | 99.6092% | 97.9165% |
| Recall | 99.2846% | 62.3109% |
| F1-score | 99.4467% | 76.1576% |
| False Positive Rate | 2.1399% | 7.2840% |

Random Forest achieved higher classification performance across all reported metrics.

### 6.1 Random Forest Confusion Matrix

| Actual / Predicted | Normal | Attack |
|---|---:|---:|
| Normal | 4,756 | 104 |
| Attack | 191 | 26,509 |

### 6.2 Linear SVM Confusion Matrix

| Actual / Predicted | Normal | Attack |
|---|---:|---:|
| Normal | 4,506 | 354 |
| Attack | 10,063 | 16,637 |

Random Forest failed to detect 191 attack records, compared with 10,063 attack records for Linear SVM.

This difference is particularly important in intrusion detection systems, where false negatives may allow malicious activity to remain undetected.

## 7. Inference Performance

Inference latency was measured using the saved models and preprocessed testing data.

The evaluation included five full-batch prediction runs and 100 individual sample prediction measurements following a warm-up operation.

Median execution times were reported.

| Metric | Random Forest | Linear SVM |
|---|---:|---:|
| Full test batch latency | 91.6808 ms | 3.7629 ms |
| Batch average latency per sample | 0.002905 ms | 0.000119 ms |
| Median single-sample latency | 38.9525 ms | 0.2483 ms |
| Model file size | 9,612,089 bytes | 1,084 bytes |

The full test batch contains 31,560 samples.

Batch average latency per sample is not equivalent to individual prediction latency because batch processing benefits from vectorization and parallel execution.

Training time was not measured during this evaluation because the saved models were reused.

## 8. Computational Resource Benchmark

A separate benchmark was conducted using the psutil library.

Each model repeatedly processed the same test dataset for at least five seconds.

Memory usage was sampled approximately every 10 milliseconds.

The benchmark environment had four logical CPU cores.

| Metric | Random Forest | Linear SVM |
|---|---:|---:|
| Benchmark duration (seconds) | 5.0256 | 5.0007 |
| Completed batches | 51 | 1,791 |
| Total predictions | 1,609,560 | 56,523,960 |
| Average process CPU usage | 306.24% | 179.35% |
| Normalized CPU usage | 76.56% | 44.84% |
| CPU time (seconds) | 15.3906 | 8.9688 |
| Baseline process RAM (MiB) | 454.76 | 444.57 |
| Observed peak process RAM (MiB) | 463.96 | 445.21 |
| Observed additional RAM (MiB) | 9.20 | 0.64 |
| Throughput (samples/second) | 320,270 | 11,303,285 |
| Average batch latency (ms) | 98.5417 | 2.7921 |

Process CPU utilization may exceed 100% when multiple logical CPU cores are utilized.

Normalized CPU utilization expresses process CPU usage relative to the total logical CPU capacity.

Linear SVM achieved approximately 35.3 times higher batch throughput than Random Forest in this benchmark.

The memory measurements represent the complete Python process rather than isolated model memory consumption.

## 9. Experimental Findings

### Random Forest

Advantages:

- High attack detection accuracy.
- High precision and recall.
- Low false positive rate.
- Significantly fewer undetected attacks.

Disadvantages:

- Higher computational resource consumption.
- Larger serialized model size.
- Higher inference latency.

### Linear SVM

Advantages:

- High inference throughput.
- Smaller serialized model size.
- Lower observed CPU utilization.
- Lower observed additional memory consumption.

Disadvantages:

- Lower classification accuracy.
- Lower attack detection recall.
- Higher false positive rate.
- Significantly more undetected attacks.

## 10. Model Selection

Random Forest is selected as the current network traffic intrusion detection model for Q-IoT Sentinel.

This selection is supported by its superior attack detection performance and lower false positive rate on the evaluated dataset.

Linear SVM is retained as a classical research baseline for future experiments.

This selection does not establish Random Forest as universally superior across other datasets, hardware configurations, or deployment environments.

## 11. Reproducibility

The experimental workflow includes the following files:

### Data Preparation and Training

- `detection/classical_ml/prepare_data.py`
- `detection/classical_ml/train_random_forest.py`
- `detection/classical_ml/train_svm.py`

### Evaluation

- `detection/evaluation/inspect_dataset.py`
- `detection/evaluation/evaluate_models.py`
- `detection/evaluation/benchmark_resources.py`

### Experimental Results

- `detection/evaluation/classical_results.json`
- `detection/evaluation/resource_results.json`

### Saved Model Artifacts

- `preprocessor.pkl`
- `random_forest_model.pkl`
- `svm_model.pkl`

Software environment information is recorded in the generated JSON result files.

The resource benchmark uses psutil version 7.2.2.

All applicable randomized splitting and model training configurations use random state 42.

The dataset must be obtained separately and placed in the expected local data directory.

## 12. Experimental Limitations

The following limitations must be considered when interpreting the results:

1. The dataset contains an imbalanced class distribution.
2. Three feature groups contain conflicting target labels.
3. Duplicate-based grouping does not eliminate all potential session-level or temporal leakage.
4. Evaluation is based on one reconstructed group-stratified holdout split rather than complete cross-validation.
5. Historical training times were not independently verified during this evaluation.
6. Inference measurements exclude preprocessing, network communication, API overhead, and database operations.
7. Resource measurements include the entire Python process.
8. Sequential model benchmarking may introduce memory allocation and caching effects.
9. Sampled peak memory may not capture short-lived memory spikes.
10. Performance measurements are specific to the tested hardware and software environment.
11. Repeated predictions measure computational throughput, not additional independent test observations.
12. Matching preprocessing statistics and reproduced metrics support reproducibility but do not independently prove the original training provenance of the serialized models.
13. Real-world deployment performance has not been established by this evaluation.

## 13. Future Quantum Machine Learning Evaluation

The next research phase will investigate whether a simulated Quantum Machine Learning model can provide measurable benefits over a comparable classical model.

The planned experiment will include:

- A manageable subset of numerical features.
- A computationally manageable dataset subset.
- Quantum feature encoding.
- Quantum Kernel SVM using Qiskit Machine Learning, subject to compatibility.
- Comparable classical kernel-based SVM baselines.
- Identical training and testing subsets across compared models.
- Consistent feature selection and preprocessing.
- Classification performance and computational cost evaluation.

The existing full-dataset Random Forest and Linear SVM results will serve as reference baselines.

They will not be treated as direct evidence of classical or quantum superiority when experimental conditions differ.

No quantum advantage is claimed at this stage.

## 14. Sensor Anomaly Detection

Sensor anomaly detection remains a separate machine learning pipeline.

The initial synthetic sensor dataset has been reviewed, and improvements related to temporal distribution, sequence identifiers, simulation independence, and scenario realism have been requested.

Final sensor model training and evaluation remain pending.

## 15. Conclusion

The classical network intrusion detection baseline evaluation has been completed successfully.

Random Forest achieved approximately 99.07% accuracy and 99.45% F1-score, while maintaining a false positive rate of approximately 2.14%.

Linear SVM demonstrated substantially higher inference throughput and lower computational resource consumption but considerably weaker attack detection performance.

These findings support the current selection of Random Forest for the network intrusion detection component of Q-IoT Sentinel.

The documented results establish a foundation for subsequent sensor anomaly detection and controlled classical-versus-quantum machine learning experiments.

---

**Classical Baseline Evaluation:** Completed  
**Quantum Machine Learning Evaluation:** Pending  
**Sensor Anomaly Detection Evaluation:** Pending

**Prepared by:** Zaid Kanaan  
**AI & Quantum Machine Learning Research Engineer**  
**Q-IoT Sentinel Project**