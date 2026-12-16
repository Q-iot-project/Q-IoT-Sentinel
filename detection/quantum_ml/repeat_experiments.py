import time
import json
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.model_selection import (
    StratifiedGroupKFold,
    train_test_split
)
from sklearn.preprocessing import (
    StandardScaler,
    MinMaxScaler
)
from sklearn.impute import SimpleImputer
from sklearn.decomposition import PCA
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

from qiskit.circuit.library import zz_feature_map
from qiskit_machine_learning.kernels import (
    FidelityStatevectorKernel
)


# 1. Experiment settings
SEEDS = [42, 43, 44, 45, 46]

TRAIN_SIZE = 200
TEST_SIZE = 100
N_FEATURES = 4

ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    ROOT / "data/raw/ML-EdgeIIoT-dataset.csv"
)


# 2. Load dataset
df = pd.read_csv(DATA_PATH, low_memory=False)

X = df.drop(
    columns=["Attack_label", "Attack_type"]
)

X = X.select_dtypes(
    include=["number"]
).copy()

y = df["Attack_label"]

assert X.shape[1] == 42

groups = pd.util.hash_pandas_object(
    X, index=False
)


# 3. Fixed outer split
splitter = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

train_idx, test_idx = next(
    splitter.split(X, y, groups)
)

assert not (
    set(groups.iloc[train_idx])
    & set(groups.iloc[test_idx])
)


# 4. Fingerprint function
def fingerprint(array):

    array = np.ascontiguousarray(array)

    sha = hashlib.sha256()

    sha.update(str(array.shape).encode())
    sha.update(str(array.dtype).encode())
    sha.update(array.tobytes())

    return sha.hexdigest()


# 5. Evaluation function
def evaluate(y_true, y_pred):

    cm = confusion_matrix(
        y_true, y_pred, labels=[0, 1]
    )

    tn, fp, fn, tp = cm.ravel()

    return {
        "accuracy": accuracy_score(
            y_true, y_pred
        ),
        "balanced_accuracy": (
            balanced_accuracy_score(
                y_true, y_pred
            )
        ),
        "precision": precision_score(
            y_true, y_pred, zero_division=0
        ),
        "recall": recall_score(
            y_true, y_pred, zero_division=0
        ),
        "f1_score": f1_score(
            y_true, y_pred, zero_division=0
        ),
        "false_positive_rate": float(
            fp / (fp + tn)
        ),
        "confusion_matrix": cm.tolist(),
        "predictions_sha256": fingerprint(y_pred)
    }


experiments = []


# 6. Repeat experiments
for seed in SEEDS:

    print(f"\nEXPERIMENT SEED: {seed}")
    print("=" * 55)

    train_small, _ = train_test_split(
        train_idx,
        train_size=TRAIN_SIZE,
        stratify=y.iloc[train_idx],
        random_state=seed
    )

    test_small, _ = train_test_split(
        test_idx,
        train_size=TEST_SIZE,
        stratify=y.iloc[test_idx],
        random_state=seed
    )

    assert not (
        set(groups.iloc[train_small])
        & set(groups.iloc[test_small])
    )

    X_train = X.iloc[train_small].copy()
    X_test = X.iloc[test_small].copy()

    y_train = y.iloc[train_small].to_numpy()
    y_test = y.iloc[test_small].to_numpy()


    # 7. Shared preprocessing
    preprocessor = Pipeline([
        (
            "imputer",
            SimpleImputer(strategy="median")
        ),
        (
            "scaler",
            StandardScaler()
        ),
        (
            "pca",
            PCA(
                n_components=N_FEATURES,
                random_state=seed
            )
        ),
        (
            "angle_scaler",
            MinMaxScaler(
                feature_range=(0, np.pi),
                clip=True
            )
        )
    ])

    X_train_q = preprocessor.fit_transform(
        X_train
    )

    X_test_q = preprocessor.transform(
        X_test
    )

    assert np.isfinite(X_train_q).all()
    assert np.isfinite(X_test_q).all()

    fingerprints = {
        "training_indices": fingerprint(train_small),
        "testing_indices": fingerprint(test_small),
        "training_features": fingerprint(X_train_q),
        "testing_features": fingerprint(X_test_q),
        "training_labels": fingerprint(y_train),
        "testing_labels": fingerprint(y_test)
    }


    # 8. Classical RBF SVM
    classical_model = SVC(
        kernel="rbf",
        C=1.0,
        gamma="scale",
        class_weight="balanced",
        random_state=seed
    )

    start = time.perf_counter()

    classical_model.fit(
        X_train_q, y_train
    )

    classical_training_time = (
        time.perf_counter() - start
    )

    start = time.perf_counter()

    classical_pred = classical_model.predict(
        X_test_q
    )

    classical_inference_time = (
        time.perf_counter() - start
    )

    classical_results = evaluate(
        y_test, classical_pred
    )

    classical_results["training_time_seconds"] = (
        classical_training_time
    )

    classical_results["inference_time_seconds"] = (
        classical_inference_time
    )


    # 9. Quantum Kernel SVM
    feature_map = zz_feature_map(
        feature_dimension=N_FEATURES,
        reps=2,
        entanglement="full"
    )

    kernel = FidelityStatevectorKernel(
        feature_map=feature_map,
        shots=None,
        enforce_psd=True
    )

    start = time.perf_counter()

    K_train = kernel.evaluate(X_train_q)

    assert K_train.shape == (
        TRAIN_SIZE, TRAIN_SIZE
    )

    assert np.isfinite(K_train).all()
    assert np.allclose(K_train, K_train.T)
    assert np.allclose(np.diag(K_train), 1)

    quantum_model = SVC(
        kernel="precomputed",
        C=1.0,
        class_weight="balanced",
        random_state=seed
    )

    quantum_model.fit(K_train, y_train)

    quantum_training_time = (
        time.perf_counter() - start
    )

    start = time.perf_counter()

    K_test = kernel.evaluate(
        X_test_q, X_train_q
    )

    assert K_test.shape == (
        TEST_SIZE, TRAIN_SIZE
    )

    assert np.isfinite(K_test).all()

    quantum_pred = quantum_model.predict(
        K_test
    )

    quantum_inference_time = (
        time.perf_counter() - start
    )

    quantum_results = evaluate(
        y_test, quantum_pred
    )

    quantum_results["training_time_seconds"] = (
        quantum_training_time
    )

    quantum_results["inference_time_seconds"] = (
        quantum_inference_time
    )


    # 10. Store experiment
    experiments.append({
        "seed": seed,
        "training_samples": len(y_train),
        "testing_samples": len(y_test),
        "feature_group_overlap": 0,
        "fingerprints": fingerprints,
        "classical": classical_results,
        "quantum": quantum_results
    })

    print(
        "Classical accuracy:",
        classical_results["accuracy"]
    )

    print(
        "Quantum accuracy:",
        quantum_results["accuracy"]
    )

    print(
        "Classical balanced accuracy:",
        classical_results["balanced_accuracy"]
    )

    print(
        "Quantum balanced accuracy:",
        quantum_results["balanced_accuracy"]
    )

    print(
        "Classical FPR:",
        classical_results["false_positive_rate"]
    )

    print(
        "Quantum FPR:",
        quantum_results["false_positive_rate"]
    )

    print("Experiment completed.")


# 11. Aggregate results
metrics = [
    "accuracy",
    "balanced_accuracy",
    "precision",
    "recall",
    "f1_score",
    "false_positive_rate",
    "training_time_seconds",
    "inference_time_seconds"
]

summary = {}

for model_name in ["classical", "quantum"]:

    summary[model_name] = {}

    for metric in metrics:

        values = [
            experiment[model_name][metric]
            for experiment in experiments
        ]

        summary[model_name][metric] = {
            "mean": float(np.mean(values)),
            "standard_deviation": float(
                np.std(values, ddof=1)
            ),
            "median": float(np.median(values)),
            "minimum": float(np.min(values)),
            "maximum": float(np.max(values))
        }


# 12. Print final comparison
print("\nFINAL REPEATED EXPERIMENT RESULTS")
print("=" * 75)

print(
    f"{'Metric':<25}"
    f"{'Classical Mean':>23}"
    f"{'Quantum Mean':>23}"
)

for metric in metrics:

    c = summary["classical"][metric]["mean"]
    q = summary["quantum"][metric]["mean"]

    c_std = summary["classical"][metric][
        "standard_deviation"
    ]

    q_std = summary["quantum"][metric][
        "standard_deviation"
    ]

    print(
        f"{metric:<25}"
        f"{c:>10.4f} +/- {c_std:.4f}"
        f"{q:>10.4f} +/- {q_std:.4f}"
    )


# 13. Count quantum improvements
quantum_fpr_wins = sum(
    experiment["quantum"]["false_positive_rate"]
    < experiment["classical"]["false_positive_rate"]
    for experiment in experiments
)

quantum_balanced_accuracy_wins = sum(
    experiment["quantum"]["balanced_accuracy"]
    > experiment["classical"]["balanced_accuracy"]
    for experiment in experiments
)

print(
    "\nQuantum lower FPR:",
    f"{quantum_fpr_wins}/{len(SEEDS)}"
)

print(
    "Quantum higher balanced accuracy:",
    f"{quantum_balanced_accuracy_wins}/{len(SEEDS)}"
)


# 14. Save report
report = {
    "experiment_settings": {
        "seeds": SEEDS,
        "outer_split_seed": 42,
        "training_samples": TRAIN_SIZE,
        "testing_samples": TEST_SIZE,
        "original_features": 42,
        "reduced_features": N_FEATURES,
        "qubits": N_FEATURES,
        "quantum_simulator": "Exact statevector",
        "quantum_feature_map": "ZZFeatureMap",
        "repetitions": 2,
        "entanglement": "full",
        "C": 1.0,
        "class_weight": "balanced",
        "classical_gamma": "scale"
    },
    "experiments": experiments,
    "summary": summary,
    "quantum_lower_fpr_count": quantum_fpr_wins,
    "quantum_higher_balanced_accuracy_count": (
        quantum_balanced_accuracy_wins
    ),
    "limitations": [
        "Small experimental sample sizes",
        "Fixed outer train-test split",
        "Subsamples may overlap across experiments",
        "Experiments are not statistically independent",
        "Class imbalance",
        "Preprocessing excluded from timing",
        "Exact statevector simulation",
        "No demonstrated general quantum advantage"
    ]
}

output_path = (
    Path(__file__).resolve().parent
    / "repeated_experiment_results.json"
)

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=4)

print("\nAll repeated experiments completed.")
print("Results saved to:", output_path)