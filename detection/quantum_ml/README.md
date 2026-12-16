# Q-IoT Sentinel — Quantum Machine Learning

## 1. Overview

This directory contains the experimental Quantum Machine Learning component of Q-IoT Sentinel.

The objective is to investigate whether a simulated Quantum Kernel SVM can provide measurable benefits over a comparable Classical RBF SVM for Industrial IoT network intrusion detection.

This component is intended for research and experimental evaluation, not production deployment.

Random Forest remains the selected operational network intrusion detection model.

## 2. Dataset

The experiments use the Edge-IIoTset dataset.

Place the original dataset at:

`data/raw/ML-EdgeIIoT-dataset.csv`

Dataset properties:

- 157,800 observations.
- 63 original columns.
- 42 selected numerical features.
- Binary classification: Normal (0) and Attack (1).
- Target column: Attack_label.

Dataset SHA-256:

`53101fad091af20bee815860962a5016b802ee45d456a141042f6183094c3c1a`

The raw dataset is excluded from Git version control.

## 3. Environment Setup

The experiments were executed using Python 3.13.5 on Windows.

Create a dedicated virtual environment from the repository root:

```cmd
py -3.13 -m venv .venv-qml
```

Activate the environment:

```cmd
.venv-qml\Scripts\activate.bat
```

Install the required dependencies:

```cmd
python -m pip install -r detection\quantum_ml\requirements.txt
```

Verify dependency compatibility:

```cmd
python -m pip check
```

The dedicated environment prevents interference with the existing backend and classical ML environments.

### Main Dependencies

| Library | Version |
|---|---|
| Qiskit | 2.6.3 |
| Qiskit Machine Learning | 0.9.1 |
| Qiskit Aer | 0.18.4 |
| scikit-learn | 1.9.1 |
| NumPy | 2.5.5 |
| pandas | 3.1.1 |
| psutil | 7.2.2 |

All recorded dependency versions are available in requirements.txt.

## 4. Experimental Configuration

| Parameter | Value |
|---|---|
| Training samples | 200 |
| Testing samples | 100 |
| Original features | 42 |
| Reduced features | 4 |
| Qubits | 4 |
| Outer split seed | 42 |
| Experiment seeds | 42, 43, 44, 45, 46 |
| Classical kernel | RBF |
| Quantum feature map | ZZFeatureMap |
| Quantum feature map repetitions | 2 |
| Entanglement | full |
| Quantum kernel | FidelityStatevectorKernel |
| Simulation | Exact statevector |
| SVM regularization C | 1.0 |
| Class weight | balanced |

Both models receive identical training and testing samples within each paired experiment.

The shared preprocessing pipeline includes median imputation, standardization, PCA, and angle scaling.

Preprocessing is fitted exclusively on training data.

## 5. Directory Structure

```text
detection/quantum_ml/
    README.md
    requirements.txt
    prepare_quantum_data.py
    train_classical_baseline.py
    train_quantum_svm.py
    compare_models.py
    benchmark_resources.py
    verify_reproducibility.py
    repeat_experiments.py
    verify_experiment_results.py
    classical_baseline_results.json
    quantum_svm_results.json
    comparison_results.json
    resource_benchmark_results.json
    reproducibility_results.json
    repeated_experiment_reference.json
    repeated_experiment_results.json
    experiment_verification_results.json
```

## 6. Execution Instructions

Run all commands from the repository root with the QML virtual environment activated.

### Step 1 — Prepare the Dataset

```cmd
python detection\quantum_ml\prepare_quantum_data.py
```

This script performs group-aware splitting, stratified subset selection, preprocessing, dimensionality reduction, and feature overlap verification.

### Step 2 — Train the Classical Baseline

```cmd
python detection\quantum_ml\train_classical_baseline.py
```

Output:

`classical_baseline_results.json`

### Step 3 — Train the Quantum SVM

```cmd
python detection\quantum_ml\train_quantum_svm.py
```

Output:

`quantum_svm_results.json`

### Step 4 — Compare Both Models

```cmd
python detection\quantum_ml\compare_models.py
```

Output:

`comparison_results.json`

### Step 5 — Benchmark Computational Resources

```cmd
python detection\quantum_ml\benchmark_resources.py
```

Output:

`resource_benchmark_results.json`

The benchmark performs five repeated measurements and reports median training time, inference time, CPU usage, RAM usage, and inference throughput.

### Step 6 — Verify Data Preparation Reproducibility

```cmd
python detection\quantum_ml\verify_reproducibility.py
```

Output:

`reproducibility_results.json`

### Step 7 — Execute Repeated Experiments

```cmd
python detection\quantum_ml\repeat_experiments.py
```

Output:

`repeated_experiment_results.json`

Five paired experiments are performed using different subsampling seeds within a fixed outer train-test split.

### Step 8 - Preserve Reference Results

The original reference results are stored in:

`repeated_experiment_reference.json`

Keep this file unchanged. The verification script uses this repository-local reference file to compare classification metrics, data fingerprints, and predictions.

### Step 9 — Repeat the Experiments

```cmd
python detection\quantum_ml\repeat_experiments.py
```

### Step 10 — Verify Experimental Reproducibility

```cmd
python detection\quantum_ml\verify_experiment_results.py
```

Output:

`experiment_verification_results.json`

The verification checks experimental settings, sample fingerprints, processed feature fingerprints, prediction fingerprints, classification metrics, and confusion matrices.

Execution times are excluded from exact equality checks.

## 7. Initial Experimental Results

| Metric | Classical RBF SVM | Quantum SVM |
|---|---:|---:|
| Accuracy | 80.00% | 81.00% |
| Balanced Accuracy | 60.78% | 83.33% |
| Precision | 88.24% | 97.14% |
| Recall | 88.24% | 80.00% |
| F1-score | 88.24% | 87.74% |
| False Positive Rate | 66.67% | 13.33% |

## 8. Repeated Experimental Results

Mean results across five paired experiments:

| Metric | Classical RBF SVM | Quantum SVM |
|---|---:|---:|
| Accuracy | 59.20% | 76.40% |
| Balanced Accuracy | 64.47% | 76.78% |
| Precision | 92.61% | 95.13% |
| Recall | 56.94% | 76.24% |
| F1-score | 69.13% | 84.44% |
| False Positive Rate | 28.00% | 22.67% |

Quantum SVM achieved:

- Higher accuracy in five out of five experiments.
- Higher balanced accuracy in four out of five experiments.
- Lower false positive rates in three out of five experiments.

These results represent exploratory observations and do not establish statistical significance or general quantum advantage.

## 9. Computational Resource Results

Median measurements across five benchmark repetitions:

| Metric | Classical RBF SVM | Quantum SVM |
|---|---:|---:|
| Training time | 0.003473 s | 1.040923 s |
| Inference time | 0.001997 s | 1.092803 s |
| Additional training RAM | 0.019531 MiB | 0.156250 MiB |
| Additional inference RAM | 0.019531 MiB | 0.082031 MiB |
| Throughput | 50,082.64 samples/s | 91.51 samples/s |

Quantum kernel computation introduces substantial computational overhead.

CPU measurements for the classical model were below the reliable resolution of the measurement method.

RAM measurements are approximate process-wide measurements rather than isolated model memory requirements.

## 10. Reproducibility Status

The following checks were successfully completed:

- Dataset fingerprint verification.
- Fourteen data preparation verification checks.
- Five repeated paired experiments.
- Identical training and testing fingerprints across reproduced runs.
- Identical classical and quantum prediction fingerprints.
- Identical classification metrics and confusion matrices.
- Zero overlap between original feature groups across training and testing partitions.

Reproducibility was verified on the same machine and software environment.

Installation from the recorded requirements in a completely fresh environment and cross-platform reproducibility have not been independently verified.

## 11. Research Limitations

- Small training and testing subsets.
- Substantial class imbalance.
- Four PCA-reduced input features.
- Fixed outer train-test split.
- Potential overlap between subsamples across experiments.
- Experiments are not statistically independent.
- No comprehensive hyperparameter optimization.
- No physical quantum hardware evaluation.
- Limited CPU and RAM measurement resolution.
- No demonstrated general quantum advantage.

A majority-class classifier predicting every observation as an attack achieves 85% accuracy but only 50% balanced accuracy and a 100% false positive rate.

Consequently, accuracy must be interpreted alongside balanced accuracy, recall, F1-score, and false positive rate.

## 12. Important Notes

- Run all scripts from the repository root.
- Generated JSON files are overwritten when their corresponding scripts are executed again.
- Preserve historical result files before running new experiments.
- The currently recorded repeated experiment results represent the second execution used for reproducibility verification.
- Execution times may vary between runs.
- The raw dataset and virtual environments must not be committed.
- Quantum SVM is not integrated into the production prediction interface.
- The separate sensor anomaly detection pipeline is outside the scope of this experiment.

## 13. Research Documentation

Full experimental methodology, results, limitations, and conclusions:

[Quantum ML Evaluation Report](../../docs/ai/quantum_ml_evaluation_report.md)

Related documentation:

- [Classical ML Evaluation Report](../../docs/ai/classical_evaluation_report.md)
- [Network Model Specification](../../docs/ai/network-model-specification.md)

## 14. Conclusion

The simulated Quantum Kernel SVM demonstrated measurable classification improvements over the selected Classical RBF SVM under specific experimental conditions.

However, these improvements were accompanied by substantial computational overhead.

Random Forest remains the operational network intrusion detection model.

The Quantum SVM remains a reproducible experimental research component for further investigation.

---

**Author:** Zaid Kanaan

**Role:** AI & Quantum Machine Learning Research Engineer

**Project:** Q-IoT Sentinel

**Date:** December 16, 2026