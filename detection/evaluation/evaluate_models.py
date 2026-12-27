
import sys
import time
import json
import platform
import joblib
import numpy as np
import pandas as pd
import sklearn

from pathlib import Path
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)

# Project paths
ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "detection" / "classical_ml"

sys.path.insert(0, str(MODEL_DIR))

from prepare_data import (
    X_test,
    X_test_processed,
    y_test,
    preprocessor,
    overlap
)

# Verify preprocessing
saved_preprocessor = joblib.load(
    MODEL_DIR / "preprocessor.pkl"
)

assert len(overlap) == 0, "Duplicate leakage detected!"

assert list(saved_preprocessor.feature_names_in_) == list(X_test.columns)

for step, attribute in [
    ("imputer", "statistics_"),
    ("scaler", "mean_"),
    ("scaler", "var_"),
    ("scaler", "scale_")
]:
    np.testing.assert_allclose(
        getattr(saved_preprocessor.named_steps[step], attribute),
        getattr(preprocessor.named_steps[step], attribute)
    )

X_eval = saved_preprocessor.transform(X_test)

np.testing.assert_allclose(
    X_eval, X_test_processed
)

print("\nPreprocessing verification: PASSED")

# Saved models
models = {
    "Random Forest": "random_forest_model.pkl",
    "Linear SVM": "svm_model.pkl"
}

results = {
    "environment": {
        "python": platform.python_version(),
        "scikit_learn": sklearn.__version__,
        "pandas": pd.__version__,
        "numpy": np.__version__,
        "platform": platform.platform(),
        "processor": platform.processor()
    },
    "test_samples": len(y_test),
    "features": X_eval.shape[1],
    "random_state": 42,
    "models": {}
}

for name, filename in models.items():

    model_path = MODEL_DIR / filename
    model = joblib.load(model_path)

    assert model.n_features_in_ == X_eval.shape[1]
    assert list(model.classes_) == [0, 1]

    # Warm-up
    model.predict(X_eval[:100])

    # Batch inference benchmark
    timings = []

    for _ in range(5):
        start = time.perf_counter()
        y_pred = model.predict(X_eval)
        timings.append(time.perf_counter() - start)

    batch_time = float(np.median(timings))

    # Single-sample inference benchmark
    single_times = []

    for i in range(100):
        start = time.perf_counter()
        model.predict(X_eval[i:i+1])
        single_times.append(time.perf_counter() - start)

    tn, fp, fn, tp = confusion_matrix(
        y_test, y_pred, labels=[0, 1]
    ).ravel()

    metrics = {
        "model_type": type(model).__name__,
        "accuracy": accuracy_score(y_test, y_pred),
        "precision": precision_score(
            y_test, y_pred, zero_division=0
        ),
        "recall": recall_score(
            y_test, y_pred, zero_division=0
        ),
        "f1_score": f1_score(
            y_test, y_pred, zero_division=0
        ),
        "false_positive_rate": float(fp / (fp + tn)),
        "confusion_matrix": [
            [int(tn), int(fp)],
            [int(fn), int(tp)]
        ],
        "batch_inference_seconds": batch_time,
        "batch_average_ms_per_sample":
            batch_time * 1000 / len(y_test),
        "single_sample_median_ms":
            float(np.median(single_times) * 1000),
        "model_file_size_bytes":
            model_path.stat().st_size,
        "training_time_seconds": None
    }

    results["models"][name] = metrics

    print("\n" + "=" * 50)
    print(name.upper())
    print("=" * 50)

    for key, value in metrics.items():
        print(f"{key}: {value}")

    print("\nClassification Report:")
    print(classification_report(
        y_test, y_pred, zero_division=0
    ))

# Save evaluation results
output_path = Path(__file__).parent / "classical_results.json"

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=4)

print("\nEvaluation completed successfully!")
print("Results saved to:", output_path)

