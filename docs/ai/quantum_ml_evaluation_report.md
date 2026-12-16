# Q-IoT Sentinel — Quantum Machine Learning Evaluation Report

**Author:** Zaid Kanaan
**Role:** AI & Quantum Machine Learning Research Engineer
**Date:** December 16, 2026
**Project:** Q-IoT Sentinel
**Status:** Experimental evaluation completed

## 1. Executive Summary

This report presents an experimental comparison between a classical Radial Basis Function Support Vector Machine (RBF SVM) and a simulated Quantum Kernel Support Vector Machine (Quantum SVM) for Industrial Internet of Things (IIoT) network intrusion detection.

Both models were evaluated using identical training and testing samples, shared preprocessing, four reduced input features, and comparable SVM regularization settings.

Across five repeated experiments, the Quantum SVM achieved higher average classification accuracy, balanced accuracy, precision, recall, and F1-score, together with a lower average false positive rate.

However, quantum kernel computation introduced substantial computational overhead compared with the classical RBF SVM.

The findings demonstrate measurable benefits under the defined experimental conditions but do not establish general quantum advantage.

Random Forest remains the selected operational network intrusion detection model.

## 2. Research Question

Can a simulated Quantum Machine Learning model provide measurable benefits over a comparable classical model for a defined Industrial IoT intrusion detection task?

The experiment investigates potential improvements in classification performance while considering computational costs, reproducibility, and practical deployment limitations.

Quantum superiority is not assumed.

## 3. Dataset Description

The experiment uses the Edge-IIoTset dataset.

| Property | Value |
|---|---|
| Dataset file | ML-EdgeIIoT-dataset.csv |
| Total observations | 157,800 |
| Original columns | 63 |
| Selected numerical features | 42 |
| Normal observations | 24,301 |
| Attack observations | 133,499 |
| Classification task | Binary classification |
| Target column | Attack_label |
| Normal label | 0 |
| Attack label | 1 |

The Attack_type column was excluded from the model inputs.

The dataset contains substantial class imbalance, with approximately 84.60% attack observations and 15.40% normal observations.

### 3.1 Dataset Fingerprint

SHA-256:

`53101fad091af20bee815860962a5016b802ee45d456a141042f6183094c3c1a`

The fingerprint supports verification of the dataset version used during the reproducibility checks.

## 4. Data Splitting and Leakage Prevention

The outer dataset split was generated using StratifiedGroupKFold with the following configuration:

- Number of folds: 5.
- Shuffle: enabled.
- Random seed: 42.
- Selected fold: first generated split.
- Grouping method: hashes of the 42 original numerical input features.

The resulting outer partitions contained:

- Training partition: 126,240 observations.
- Testing partition: 31,560 observations.

Smaller stratified subsets were selected from these partitions for quantum simulation.

| Property | Training | Testing |
|---|---:|---:|
| Total samples | 200 | 100 |
| Normal samples | 31 | 15 |
| Attack samples | 169 | 85 |

The number of identical original feature groups shared between training and testing was zero.

This grouping strategy prevents identical original feature vectors from appearing across the selected training and testing partitions. It does not eliminate every possible form of dataset leakage, such as correlations between related network sessions.

## 5. Shared Preprocessing Pipeline

Both models used the same preprocessing pipeline:

1. Median imputation using SimpleImputer.
2. Numerical standardization using StandardScaler.
3. Dimensionality reduction using Principal Component Analysis (PCA).
4. MinMaxScaler with a feature range of zero to pi and clipping enabled.

All preprocessing parameters were fitted exclusively on the selected training samples.

The fitted preprocessing pipeline was subsequently applied to the corresponding testing samples without additional fitting.

### 5.1 Dimensionality Reduction

The original 42 numerical features were reduced to four principal components.

For the initial experiment using seed 42:

| Component | Explained Variance |
|---|---:|
| PC1 | 17.05% |
| PC2 | 13.86% |
| PC3 | 12.28% |
| PC4 | 7.52% |
| Total | 50.72% |

The four reduced features were selected to limit quantum simulation complexity.

Retained variance does not necessarily represent retained classification information.

## 6. Classical Model Configuration

The classical comparison model was implemented using scikit-learn SVC with an RBF kernel.

| Parameter | Value |
|---|---|
| Model | Classical RBF Kernel SVM |
| Kernel | RBF |
| C | 1.0 |
| Gamma | scale |
| Class weight | balanced |
| Initial random seed | 42 |
| Input features | 4 |

The RBF SVM was selected as a comparable nonlinear kernel-based classical model.

The previously evaluated full-feature Linear SVM and Random Forest models were not used as direct matched-input quantum baselines.

## 7. Quantum Model Configuration

The quantum model was implemented using Qiskit Machine Learning and scikit-learn.

| Parameter | Value |
|---|---|
| Model | Quantum Kernel SVM |
| Quantum feature map | ZZFeatureMap |
| Number of qubits | 4 |
| Feature map repetitions | 2 |
| Entanglement | full |
| Kernel implementation | FidelityStatevectorKernel |
| Simulation method | Exact statevector |
| Shots | None |
| Positive semidefinite enforcement | Enabled |
| SVM kernel | precomputed |
| C | 1.0 |
| Class weight | balanced |
| Initial random seed | 42 |

The quantum feature map encodes classical input features into simulated quantum states.

The fidelity-based quantum kernel measures similarity between encoded quantum states.

The resulting kernel matrices were supplied to a classical SVM classifier.

### 7.1 Kernel Matrix Dimensions

- Training kernel matrix: 200 x 200.
- Testing kernel matrix: 100 x 200.

Validation checks confirmed finite kernel values, expected matrix dimensions, training matrix symmetry, and approximately unit diagonal values.

The experiment was performed using classical simulation. No physical quantum hardware was used.

## 8. Initial Experiment Results

The initial matched-input experiment used random seed 42.

| Metric | Classical RBF SVM | Quantum SVM |
|---|---:|---:|
| Accuracy | 80.00% | 81.00% |
| Balanced Accuracy | 60.78% | 83.33% |
| Precision | 88.24% | 97.14% |
| Recall | 88.24% | 80.00% |
| F1-score | 88.24% | 87.74% |
| False Positive Rate | 66.67% | 13.33% |
| Training Time | 0.004216 s | 1.287458 s |
| Inference Time | 0.001974 s | 1.405835 s |

Quantum training and inference times include the corresponding quantum kernel computations.

Preprocessing time is excluded from both models.

### 8.1 Confusion Matrices

Rows represent actual labels, and columns represent predicted labels. The label order is normal followed by attack.

**Classical RBF SVM**

| Actual / Predicted | Normal | Attack |
|---|---:|---:|
| Normal | 5 | 10 |
| Attack | 10 | 75 |

**Quantum SVM**

| Actual / Predicted | Normal | Attack |
|---|---:|---:|
| Normal | 13 | 2 |
| Attack | 17 | 68 |

The Quantum SVM reduced false positives from 10 to 2, corresponding to an 80% relative reduction in the false positive rate for this experiment.

However, false negatives increased from 10 to 17.

This demonstrates a trade-off between false alarms and missed attacks.

## 9. Computational Resource Evaluation

Resource benchmarking was performed using psutil and time.perf_counter.

Both models were trained and evaluated five times using the same initial dataset subset.

The median measurements are reported below.

| Metric | Classical RBF SVM | Quantum SVM |
|---|---:|---:|
| Training Time | 0.003473 s | 1.040923 s |
| Inference Time | 0.001997 s | 1.092803 s |
| Training CPU Time | Below reliable measurement resolution | 1.078125 s |
| Inference CPU Time | Below reliable measurement resolution | 1.109375 s |
| Normalized Training CPU Usage | Not reliably resolved | 25.47% |
| Normalized Inference CPU Usage | Not reliably resolved | 25.48% |
| Additional Training RAM | 0.019531 MiB | 0.156250 MiB |
| Additional Inference RAM | 0.019531 MiB | 0.082031 MiB |
| Inference Throughput | 50,082.64 samples/s | 91.51 samples/s |

### 9.1 Computational Overhead

Based on median execution times:

- Quantum training required approximately 299.7 times the classical training time.
- Quantum inference required approximately 547.2 times the classical inference time.

These results indicate substantial simulation overhead.

### 9.2 Resource Measurement Limitations

CPU measurements for the classical model returned zero because its execution duration was below the reliable resolution of the measurement method.

This does not indicate an absence of CPU consumption.

RAM measurements represent process-wide resident memory rather than isolated model memory.

Memory was sampled at approximately five-millisecond intervals, which may miss short-lived allocation peaks.

Both models were benchmarked sequentially within the same Python process. Library loading, memory allocation behavior, caching, and execution order may influence the measurements.

Consequently, these measurements should be interpreted as approximate local benchmarking results rather than universal hardware requirements.

## 10. Repeated Experimental Evaluation

Five paired experiments were performed using the following random seeds:

- 42
- 43
- 44
- 45
- 46

Each experiment used 200 training samples and 100 testing samples selected from the fixed outer partitions.

Both models received identical samples and preprocessing within each experiment.

Model hyperparameters were held constant except for the random seed.

### 10.1 Accuracy Across Experiments

| Seed | Classical Accuracy | Quantum Accuracy |
|---|---:|---:|
| 42 | 80% | 81% |
| 43 | 58% | 68% |
| 44 | 46% | 71% |
| 45 | 57% | 81% |
| 46 | 55% | 81% |

Quantum SVM achieved higher accuracy in all five experiments.

### 10.2 Balanced Accuracy Across Experiments

| Seed | Classical | Quantum |
|---|---:|---:|
| 42 | 60.78% | 83.33% |
| 43 | 67.06% | 67.45% |
| 44 | 57.25% | 77.45% |
| 45 | 71.96% | 69.61% |
| 46 | 65.29% | 86.08% |

Quantum SVM achieved higher balanced accuracy in four out of five experiments.

### 10.3 False Positive Rate Across Experiments

| Seed | Classical FPR | Quantum FPR |
|---|---:|---:|
| 42 | 66.67% | 13.33% |
| 43 | 20.00% | 33.33% |
| 44 | 26.67% | 13.33% |
| 45 | 6.67% | 46.67% |
| 46 | 20.00% | 6.67% |

Quantum SVM achieved a lower false positive rate in three out of five experiments.

The initial 80% relative FPR reduction was therefore not consistently reproduced across all sample selections.

### 10.4 Aggregate Classification Results

Results are reported as mean plus or minus sample standard deviation.

| Metric | Classical RBF SVM | Quantum SVM |
|---|---:|---:|
| Accuracy | 59.20% ± 12.56% | 76.40% ± 6.39% |
| Balanced Accuracy | 64.47% ± 5.68% | 76.78% ± 8.19% |
| Precision | 92.61% ± 3.74% | 95.13% ± 3.26% |
| Recall | 56.94% ± 18.14% | 76.24% ± 7.78% |
| F1-score | 69.13% ± 11.66% | 84.44% ± 4.84% |
| False Positive Rate | 28.00% ± 22.80% | 22.67% ± 16.73% |

### 10.5 Aggregate Improvements

The observed average differences between Quantum SVM and Classical RBF SVM were approximately:

| Metric | Difference |
|---|---:|
| Accuracy | +17.20 percentage points |
| Balanced Accuracy | +12.31 percentage points |
| Precision | +2.52 percentage points |
| Recall | +19.30 percentage points |
| F1-score | +15.31 percentage points |
| False Positive Rate | -5.33 percentage points |

These differences describe the observed experiments and do not establish statistical significance.

### 10.6 Repeated Experiment Execution Times

| Metric | Classical RBF SVM | Quantum SVM |
|---|---:|---:|
| Initial mean training time | 0.0036 s | 1.0540 s |
| Initial mean inference time | 0.0018 s | 1.1018 s |
| Reproduction mean training time | 0.0037 s | 0.9888 s |
| Reproduction mean inference time | 0.0019 s | 1.0479 s |

The variation between execution times is expected because computational performance depends on system conditions.

## 11. Majority-Class Baseline

The selected testing subsets contain 85 attack observations and 15 normal observations.

A classifier that predicts every observation as an attack would achieve:

| Metric | Majority-Class Baseline |
|---|---:|
| Accuracy | 85.00% |
| Balanced Accuracy | 50.00% |
| Precision | 85.00% |
| Recall | 100.00% |
| F1-score | 91.89% |
| False Positive Rate | 100.00% |

Neither experimental SVM achieved higher average raw accuracy or F1-score than this majority-class baseline.

However, both models achieved higher average balanced accuracy and substantially lower false positive rates.

This demonstrates why accuracy and attack-class F1-score should not be interpreted independently of class imbalance, normal-class detection, and false positive rates.

## 12. Reproducibility Verification

Two levels of reproducibility verification were completed.

### 12.1 Data Preparation Verification

The data preparation procedure was executed twice within the same environment.

All 14 verification checks passed.

Verified properties included:

- Dataset SHA-256 fingerprint.
- Data preparation script fingerprint.
- Feature names and ordering.
- Training and testing index fingerprints.
- Processed training and testing feature fingerprints.
- Training and testing label fingerprints.
- Sample counts.
- Random seed.
- Feature group overlap.

### 12.2 Model Experiment Verification

All five paired experiments were executed a second time.

The original and reproduced results were compared automatically.

The following checks passed for every seed:

- Matching experimental settings.
- Identical data fingerprints.
- Identical classical prediction fingerprints.
- Identical quantum prediction fingerprints.
- Identical classification metrics.
- Identical confusion matrices.
- Zero feature group overlap.

Aggregate classification results were also identical.

Execution time equality was intentionally excluded from the verification requirements.

These findings establish reproducibility within the tested machine and software environment.

Cross-platform and fresh-environment reproducibility have not been independently verified.

## 13. Software Environment

| Component | Version |
|---|---|
| Python | 3.13.5 |
| Qiskit | 2.6.3 |
| Qiskit Machine Learning | 0.9.1 |
| Qiskit Aer | 0.18.4 |
| scikit-learn | 1.9.1 |
| NumPy | 2.5.5 |
| pandas | 3.1.1 |
| SciPy | 1.18.1 |
| joblib | 1.6.0 |
| psutil | 7.2.2 |

Operating system: Windows.

The QML experiments were conducted in a dedicated virtual environment named `.venv-qml`.

Qiskit Aer was successfully tested using a two-qubit Bell-state circuit. The actual quantum kernel experiments used exact statevector fidelity calculations.

Detailed environment information is also available in the generated JSON reports.

## 14. Research Limitations

The following limitations must be considered when interpreting the results:

1. The quantum experiment uses only 200 training samples and 100 testing samples per experiment.
2. The original 42 features were reduced to four principal components.
3. The dataset is substantially imbalanced.
4. Each testing subset contains only 15 normal observations, limiting the precision of FPR estimates.
5. All experiments share the same outer train-test split.
6. Subsamples may overlap between experiments.
7. The five experiments are not statistically independent.
8. Comprehensive hyperparameter optimization was not performed.
9. The classical RBF kernel and quantum fidelity kernel have different mathematical properties.
10. Quantum computation was simulated using classical hardware.
11. Hardware noise and physical quantum execution were not evaluated.
12. Computational resource measurements have limited resolution.
13. Statistical significance has not been established.
14. Generalization to independent external datasets has not been verified.
15. Group-based splitting prevents identical original feature vectors from crossing partitions but does not guarantee the absence of every possible leakage mechanism.

The repeated experiments were conducted after observing the initial experiment and should be interpreted as exploratory rather than confirmatory evidence.

## 15. Operational Model Selection

The previously evaluated full-feature Random Forest model remains the selected operational network intrusion detection model.

Its previously recorded performance includes:

| Metric | Random Forest |
|---|---:|
| Accuracy | 99.07% |
| Precision | 99.61% |
| Recall | 99.28% |
| F1-score | 99.45% |
| False Positive Rate | 2.14% |

These results were obtained using a larger training and testing dataset and 42 numerical features.

Therefore, they must not be interpreted as a controlled, matched-input comparison against the four-feature Quantum SVM.

The operational model selection reflects the existing Random Forest evaluation, backend integration, and the substantial computational overhead observed in the simulated quantum experiment.

The Quantum SVM remains a research prototype rather than a production replacement.

## 16. Experimental Artifacts

The following scripts are located in `detection/quantum_ml/`:

| Script | Purpose |
|---|---|
| prepare_quantum_data.py | Shared data preparation |
| train_classical_baseline.py | Classical RBF SVM training and evaluation |
| train_quantum_svm.py | Quantum kernel SVM training and evaluation |
| compare_models.py | Initial model comparison |
| benchmark_resources.py | CPU, RAM, and execution-time benchmarking |
| verify_reproducibility.py | Data preparation verification |
| repeat_experiments.py | Five paired experiments |
| verify_experiment_results.py | Prediction and result reproducibility verification |

Generated result files:

- classical_baseline_results.json
- quantum_svm_results.json
- comparison_results.json
- resource_benchmark_results.json
- reproducibility_results.json
- repeated_experiment_results.json
- experiment_verification_results.json

The original dataset is maintained locally and is not intended to be committed to the repository.

The experiment verification script requires a reference copy of the first repeated experiment report before the second execution.

## 17. Future Research

Recommended future investigations include:

- Larger training and testing subsets.
- Independent evaluation partitions.
- Additional classical kernel baselines.
- Controlled hyperparameter optimization.
- Group-aware cross-validation.
- Session-aware or capture-aware leakage prevention.
- Alternative quantum feature maps.
- Additional feature dimensions and qubit counts.
- Improved CPU and memory benchmarking.
- Statistical uncertainty analysis.
- External dataset validation.
- Quantum hardware or noisy simulation experiments, where practical.

The separate IoT sensor anomaly detection pipeline remains outside the scope of this network intrusion detection experiment.

## 18. Conclusion

The experimental evaluation demonstrates that a simulated Quantum Kernel SVM can provide measurable classification benefits over the selected Classical RBF SVM under specific small-scale Industrial IoT intrusion detection conditions.

Across five paired experiments, the Quantum SVM achieved higher average balanced accuracy, recall, precision, and F1-score, together with a lower average false positive rate.

The classification results and prediction fingerprints were reproduced successfully in a second execution.

Nevertheless, the Quantum SVM introduced substantial computational overhead, and its performance improvements were not consistent across every metric and experiment.

The limited dataset subsets, class imbalance, dimensionality reduction, and shared outer split prevent broad conclusions regarding quantum superiority.

Accordingly, this research provides exploratory evidence of potential quantum kernel benefits but does not establish general quantum advantage.

Random Forest remains the operational network intrusion detection model, while Quantum SVM serves as a reproducible experimental research component of Q-IoT Sentinel.
