# Q-IoT Sentinel – Machine Learning

## Overview

This module implements classical machine learning for Industrial IoT network intrusion detection.

**Research Engineer:** Zaid Kanaan

## Current Implementation

- Random Forest Classifier
- Linear Support Vector Machine (Linear SVM)
- Data preprocessing and leakage auditing
- Classification performance evaluation
- CPU, RAM, latency, and throughput benchmarking

## Dataset

- Dataset: Edge-IIoTset
- Records: 157,800
- Input features: 42 numerical features
- Target: `Attack_label`
- Normal: 0
- Attack: 1

Place the original dataset at:

`data/raw/ML-EdgeIIoT-dataset.csv`

The raw dataset is excluded from Git.

## Environment Setup

Python version: 3.13.5

Run all commands from the repository root.

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r detection/requirements.txt
```

## Data Preparation

```cmd
python detection/classical_ml/prepare_data.py
```

Preprocessing includes:

- Numerical feature selection
- StratifiedGroupKFold splitting
- 80% training and 20% testing
- Random seed: 42
- Median imputation
- Standard scaling
- Training-only preprocessing fitting
- Duplicate feature leakage auditing

## Model Training

```cmd
python detection/classical_ml/train_random_forest.py
python detection/classical_ml/train_svm.py
```

The training scripts save the models and preprocessing artifact locally under `detection/classical_ml/`.

These local artifacts are excluded from Git. Training overwrites existing local model artifacts.

## Model Evaluation

```cmd
python detection/evaluation/evaluate_models.py
```

## Resource Benchmarking

```cmd
python detection/evaluation/benchmark_resources.py
```

Evaluation includes accuracy, precision, recall, F1-score, false positive rate, confusion matrices, inference latency, CPU usage, memory usage, and throughput.

## Recorded Results

| Metric | Random Forest | Linear SVM |
|---|---:|---:|
| Accuracy | 99.07% | 66.99% |
| Precision | 99.61% | 97.92% |
| Recall | 99.28% | 62.31% |
| F1-score | 99.45% | 76.16% |
| False Positive Rate | 2.14% | 7.28% |

Random Forest is the selected classical model for the current network intrusion detection integration.

## Reproducibility Notes

- No identical feature rows were found across the training and testing partitions.
- Three feature groups contain conflicting labels.
- Classification metrics were reproduced using the existing saved models.
- Runtime measurements may vary depending on hardware and system load.
- Training time has not been independently verified in the current evaluation.
- Evaluation scripts overwrite their corresponding JSON result files. Preserve the original results before rerunning benchmarks.
- Fresh environment installation and full retraining have not yet been independently verified.

## Documentation

- `docs/ai/network-model-specification.md`
- `docs/ai/classical_evaluation_report.md`

## Future Work

- Quantum Kernel SVM implementation
- Fair classical and quantum model comparison
- Separate sensor anomaly detection pipeline
- Further experimental validation

No quantum advantage is claimed at this stage.