
from pathlib import Path
import sys
import json
import time
import platform
import hashlib

import numpy as np
import pandas as pd
import sklearn
import joblib

from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)

from prepare_sensor_data import prepare_sensor_data


ROOT = Path(__file__).resolve().parents[2]

RANDOM_STATE = 42

OUTPUT_DIR = (
    ROOT / "data" / "raw" / "sensor_ml_outputs"
)


def create_models():

    return {
        "Random Forest": RandomForestClassifier(
            n_estimators=100,
            class_weight="balanced",
            random_state=RANDOM_STATE,
            n_jobs=-1
        ),

        "SVM": Pipeline([
            (
                "scaler",
                StandardScaler()
            ),
            (
                "classifier",
                SVC(
                    kernel="rbf",
                    C=1.0,
                    gamma="scale",
                    class_weight="balanced",
                    random_state=RANDOM_STATE
                )
            )
        ])
    }


def calculate_metrics(y_true, y_pred):

    cm = confusion_matrix(
        y_true,
        y_pred,
        labels=[0, 1]
    )

    tn, fp, fn, tp = cm.ravel()

    fpr = (
        float(fp / (fp + tn))
        if fp + tn > 0
        else None
    )

    return {
        "accuracy": float(
            accuracy_score(y_true, y_pred)
        ),

        "balanced_accuracy": float(
            balanced_accuracy_score(y_true, y_pred)
        ),

        "precision": float(
            precision_score(
                y_true, y_pred, zero_division=0
            )
        ),

        "recall": float(
            recall_score(
                y_true, y_pred, zero_division=0
            )
        ),

        "f1_score": float(
            f1_score(
                y_true, y_pred, zero_division=0
            )
        ),

        "false_positive_rate": fpr,

        "confusion_matrix": cm.tolist(),

        "classification_report": classification_report(
            y_true,
            y_pred,
            labels=[0, 1],
            target_names=["Normal", "Attack"],
            output_dict=True,
            zero_division=0
        )
    }


def benchmark_inference(model, X_test):

    model.predict(X_test.iloc[:100])

    batch_times = []

    for _ in range(5):

        start = time.perf_counter()

        model.predict(X_test)

        batch_times.append(
            time.perf_counter() - start
        )

    single_times = []

    for i in range(min(100, len(X_test))):

        sample = X_test.iloc[i:i + 1]

        start = time.perf_counter()

        model.predict(sample)

        single_times.append(
            time.perf_counter() - start
        )

    batch_median = float(
        np.median(batch_times)
    )

    return {
        "batch_inference_seconds": batch_median,

        "average_batch_ms_per_sample": (
            batch_median * 1000 / len(X_test)
        ),

        "median_single_sample_ms": float(
            np.median(single_times) * 1000
        ),

        "batch_repetitions": 5,

        "single_sample_repetitions": len(single_times)
    }
def validate_evaluation_alignment(X, y, metadata):

    if not (len(X) == len(y) == len(metadata)):
        raise ValueError(
            "Evaluation data length mismatch."
        )

    if not (
        X.index.is_unique
        and y.index.is_unique
        and metadata.index.is_unique
    ):
        raise ValueError(
            "Duplicate evaluation indices."
        )

    if not (
        X.index.equals(y.index)
        and X.index.equals(metadata.index)
    ):
        raise ValueError(
            "Evaluation index mismatch."
        )

    if not np.array_equal(
        X.to_numpy(),
        metadata[X.columns.tolist()].to_numpy()
    ):
        raise ValueError(
            "Metadata feature values mismatch."
        )

    expected_labels = metadata[
        "ground_truth_label"
    ].map({
        "normal": 0,
        "attack": 1
    })

    if not np.array_equal(
        y.to_numpy(),
        expected_labels.to_numpy()
    ):
        raise ValueError(
            "Ground-truth label mismatch."
        )

    print("Evaluation alignment: PASSED")

    return True

def train_and_evaluate(
    model_name,
    model,
    prepared
):

    X_train = prepared["X_train"]
    X_test = prepared["X_test"]

    y_train = prepared["y_train"]
    y_test = prepared["y_test"]

    print("\n" + "=" * 65)
    print("TRAINING:", model_name)
    print("=" * 65)

    start = time.perf_counter()

    model.fit(X_train, y_train)

    training_time = (
        time.perf_counter() - start
    )
    from evaluate_sensor_breakdown import evaluate_breakdown

    test_metadata = prepared["test_metadata"]

    validate_evaluation_alignment(
        X_test,
        y_test,
        test_metadata
    )

    predictions = model.predict(X_test)

    metrics = calculate_metrics(
        y_test,
        predictions
    )

    metrics["detailed_evaluation"] = evaluate_breakdown(
        y_test,
        predictions,
        test_metadata
    )

    print("\nDETAILED EVALUATION")
    print("-" * 50)

    for sensor, result in metrics[
        "detailed_evaluation"
    ]["per_sensor"].items():

        print(
            sensor,
            "- Accuracy:",
            result.get("accuracy")
        )

    for anomaly, result in metrics[
        "detailed_evaluation"
    ]["per_anomaly"].items():

        print(
            anomaly,
            "- Detection rate:",
            result["detection_rate"]
        )
    

    metrics["training_time_seconds"] = (
        training_time
    )

    metrics["inference"] = benchmark_inference(
        model,
        X_test
    )

    model_filename = (
        model_name.lower().replace(" ", "_")
        + "_sensor_model.pkl"
    )

    model_path = OUTPUT_DIR / model_filename

    joblib.dump(model, model_path)

    metrics["model_file"] = model_filename

    metrics["model_size_bytes"] = (
        model_path.stat().st_size
    )

    metrics["model_parameters"] = (
        model.get_params()
    )

    print("\nMODEL RESULTS")
    print("-" * 50)

    for key in [
        "accuracy",
        "balanced_accuracy",
        "precision",
        "recall",
        "f1_score",
        "false_positive_rate",
        "training_time_seconds"
    ]:

        print(
            f"{key}: {metrics[key]:.6f}"
        )

    print("\nConfusion Matrix:")

    print(
        np.array(metrics["confusion_matrix"])
    )

    print("\nInference:")

    print(
        json.dumps(
            metrics["inference"],
            indent=4
        )
    )

    print("\nModel saved:", model_path)

    return metrics


def main():

    if len(sys.argv) != 2:

        raise ValueError(
            "Provide the verified dataset path."
        )

    data_path = Path(sys.argv[1])

    if not data_path.is_file():

        raise FileNotFoundError(
            f"Dataset not found: {data_path}"
        )

    print("=" * 65)
    print("Q-IoT Sentinel - Sensor Model Training")
    print("=" * 65)

    dataset = pd.read_csv(data_path)

    dataset_hash = hashlib.sha256(
        data_path.read_bytes()
    ).hexdigest()

    prepared = prepare_sensor_data(dataset)

    if prepared["run_overlap"] != 0:

        raise RuntimeError(
            "Simulation run leakage detected."
        )

    if prepared["sequence_overlap"] != 0:

        raise RuntimeError(
            "Sequence leakage detected."
        )

    if len(prepared["feature_names"]) != 22:

        raise RuntimeError(
            "Unexpected number of features."
        )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    results = {
        "experiment": (
            "Sensor Anomaly Detection"
        ),

        "evaluation_method": (
            "Group-based holdout"
        ),

        "dataset": {
            "filename": data_path.name,
            "sha256": dataset_hash,
            "total_records": len(dataset)
        },

        "random_state": RANDOM_STATE,

        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scikit_learn": sklearn.__version__,
            "joblib": joblib.__version__
        },

        "features": prepared["feature_names"],

        "split": {
            "training_runs": sorted(
                map(str, prepared["train_runs"])
            ),

            "testing_runs": sorted(
                map(str, prepared["test_runs"])
            ),

            "training_samples": len(
                prepared["X_train"]
            ),

            "testing_samples": len(
                prepared["X_test"]
            ),

            "run_overlap": prepared["run_overlap"],

            "sequence_overlap": (
                prepared["sequence_overlap"]
            ),

            "feature_overlap": (
                prepared["feature_overlap"]
            )
        },

        "models": {}
    }

    for model_name, model in create_models().items():

        results["models"][model_name] = (
            train_and_evaluate(
                model_name,
                model,
                prepared
            )
        )

    results_path = (
        OUTPUT_DIR / "sensor_model_results.json"
    )

    with open(
        results_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            results,
            file,
            indent=4,
            default=str
        )

    print("\n" + "=" * 65)
    print("SENSOR MODEL EVALUATION COMPLETED")
    print("=" * 65)

    print("Results saved:", results_path)


if __name__ == "__main__":

    main()
