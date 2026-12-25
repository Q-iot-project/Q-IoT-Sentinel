
from pathlib import Path
import sys
import json
import time
import hashlib
import platform

import numpy as np
import pandas as pd
import sklearn

from sklearn.model_selection import LeaveOneGroupOut

from prepare_sensor_data import (
    validate_dataset,
    get_sequence_keys
)

from extract_sensor_features import extract_features

from train_sensor_models import (
    create_models,
    calculate_metrics,
    validate_evaluation_alignment
)

from evaluate_sensor_breakdown import evaluate_breakdown
from aggregate_sensor_results import aggregate_all_models


ROOT = Path(__file__).resolve().parents[2]

OUTPUT_DIR = (
    ROOT / "data" / "raw" / "sensor_ml_outputs"
)

METRIC_NAMES = [
    "accuracy",
    "balanced_accuracy",
    "precision",
    "recall",
    "f1_score",
    "false_positive_rate",
    "training_time_seconds",
    "inference_time_seconds"
]


def prepare_fold(train_raw, test_raw):

    train_runs = set(
        train_raw["simulation_run_id"]
    )

    test_runs = set(
        test_raw["simulation_run_id"]
    )

    if train_runs.intersection(test_runs):
        raise RuntimeError(
            "Simulation run leakage detected."
        )

    train_sequences = get_sequence_keys(train_raw)
    test_sequences = get_sequence_keys(test_raw)

    if train_sequences.intersection(test_sequences):
        raise RuntimeError(
            "Sequence leakage detected."
        )

    X_train, y_train, train_metadata, train_names = (
        extract_features(train_raw)
    )

    X_test, y_test, test_metadata, test_names = (
        extract_features(test_raw)
    )

    if train_names != test_names:
        raise RuntimeError(
            "Feature order mismatch."
        )

    if len(train_names) != 22:
        raise RuntimeError(
            "Expected 22 input features."
        )

    if set(y_train.unique()) != {0, 1}:
        raise ValueError(
            "Training fold must contain both classes."
        )

    if set(y_test.unique()) != {0, 1}:
        raise ValueError(
            "Testing fold must contain both classes."
        )

    expected_sensors = {
        "temperature",
        "pressure",
        "water-flow"
    }

    for metadata in [train_metadata, test_metadata]:

        if set(metadata["sensor_type"]) != expected_sensors:
            raise ValueError(
                "Sensor coverage missing in fold."
            )

    if not np.isfinite(X_train.to_numpy()).all():
        raise ValueError("Invalid training features.")

    if not np.isfinite(X_test.to_numpy()).all():
        raise ValueError("Invalid testing features.")

    feature_overlap = len(
        set(pd.util.hash_pandas_object(
            X_train, index=False
        )).intersection(
            set(pd.util.hash_pandas_object(
                X_test, index=False
            ))
        )
    )

    return {
        "X_train": X_train,
        "X_test": X_test,
        "y_train": y_train,
        "y_test": y_test,
        "test_metadata": test_metadata,
        "feature_names": train_names,
        "train_runs": sorted(map(str, train_runs)),
        "test_runs": sorted(map(str, test_runs)),
        "run_overlap": 0,
        "sequence_overlap": 0,
        "feature_overlap": feature_overlap
    }


def evaluate_model(model, prepared):

    X_train = prepared["X_train"]
    X_test = prepared["X_test"]

    y_train = prepared["y_train"]
    y_test = prepared["y_test"]

    start = time.perf_counter()

    model.fit(X_train, y_train)

    training_time = (
        time.perf_counter() - start
    )

    model.predict(X_test.iloc[:100])

    inference_times = []

    for _ in range(5):

        start = time.perf_counter()

        predictions = model.predict(X_test)

        inference_times.append(
            time.perf_counter() - start
        )

    test_metadata = prepared["test_metadata"]

    validate_evaluation_alignment(X_test, y_test, test_metadata)

    metrics = calculate_metrics(
        y_test,
        predictions
    )

    metrics["detailed_evaluation"] = evaluate_breakdown(
        y_test,
        predictions,
        test_metadata
    )

    metrics["training_time_seconds"] = (
        training_time
    )

    metrics["inference_time_seconds"] = float(
        np.median(inference_times)
    )

    metrics["inference_repetitions"] = 5

    metrics["model_parameters"] = model.get_params()

    return metrics


def summarize_results(folds):

    summary = {}

    for model_name in create_models():

        summary[model_name] = {}

        for metric_name in METRIC_NAMES:

            values = [
                fold["models"][model_name][metric_name]
                for fold in folds
            ]

            summary[model_name][metric_name] = {
                "mean": float(np.mean(values)),
                "std": float(np.std(values, ddof=1)),
                "min": float(np.min(values)),
                "max": float(np.max(values))
            }

        matrices = [
            np.array(
                fold["models"][model_name][
                    "confusion_matrix"
                ]
            )
            for fold in folds
        ]

        summary[model_name][
            "combined_confusion_matrix"
        ] = np.sum(matrices, axis=0).tolist()

    return summary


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

    dataset = pd.read_csv(data_path)

    validate_dataset(dataset)

    groups = dataset["simulation_run_id"]

    splitter = LeaveOneGroupOut()

    fold_count = splitter.get_n_splits(
        groups=groups
    )

    print("=" * 65)
    print("Q-IoT Sentinel - Sensor Cross-Validation")
    print("=" * 65)

    print("Simulation runs:", groups.nunique())
    print("Number of folds:", fold_count)

    results = {
        "experiment": "Sensor Anomaly Detection",

        "evaluation_method": (
            "Leave-One-Group-Out Cross-Validation"
        ),

        "evaluation_scope": (
            "Exploratory simulation-based evaluation"
        ),

        "dataset": {
            "filename": data_path.name,

            "sha256": hashlib.sha256(
                data_path.read_bytes()
            ).hexdigest(),

            "total_records": len(dataset)
        },

        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit_learn": sklearn.__version__
        },

        "number_of_folds": fold_count,

        "folds": []
    }

    tested_runs = []

    for fold_number, (train_idx, test_idx) in enumerate(
        splitter.split(
            dataset,
            dataset["ground_truth_label"],
            groups=groups
        ),
        start=1
    ):

        print("\n" + "=" * 65)
        print(f"FOLD {fold_number}/{fold_count}")
        print("=" * 65)

        train_raw = dataset.iloc[train_idx].copy()
        test_raw = dataset.iloc[test_idx].copy()

        prepared = prepare_fold(
            train_raw,
            test_raw
        )

        tested_runs.extend(prepared["test_runs"])

        print("Training runs:", prepared["train_runs"])
        print("Testing runs:", prepared["test_runs"])

        fold_result = {
            "fold": fold_number,

            "training_runs": prepared["train_runs"],

            "testing_runs": prepared["test_runs"],

            "training_samples": len(
                prepared["X_train"]
            ),

            "testing_samples": len(
                prepared["X_test"]
            ),

            "feature_names": prepared["feature_names"],

            "run_overlap": prepared["run_overlap"],

            "sequence_overlap": (
                prepared["sequence_overlap"]
            ),

            "feature_overlap": (
                prepared["feature_overlap"]
            ),

            "models": {}
        }

        if prepared["feature_overlap"] > 0:
            print(
                "WARNING: Identical feature vectors "
                "require review."
            )

        for model_name, model in create_models().items():

            print("\nEvaluating:", model_name)

            metrics = evaluate_model(
                model,
                prepared
            )

            fold_result["models"][model_name] = metrics

            for metric_name in METRIC_NAMES:

                print(
                    f"{metric_name}: "
                    f"{metrics[metric_name]:.6f}"
                )

        results["folds"].append(fold_result)

    expected_runs = sorted(
        map(str, groups.unique())
    )

    if sorted(tested_runs) != expected_runs:
        raise RuntimeError(
            "Each run must be tested exactly once."
        )

    results["run_coverage_verified"] = True

    results["summary"] = summarize_results(
        results["folds"]
    )

    results["pooled_detailed_evaluation"] = aggregate_all_models(results["folds"])

    print("Pooled detailed evaluation: PASS")

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        OUTPUT_DIR /
        "sensor_cross_validation_results.json"
    )

    with open(
        output_path,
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
    print("CROSS-VALIDATION SUMMARY")
    print("=" * 65)

    for model_name, summary in results["summary"].items():

        print("\nMODEL:", model_name)

        for metric_name in METRIC_NAMES:

            stats = summary[metric_name]

            print(
                f"{metric_name}: "
                f"{stats['mean']:.6f} "
                f"+/- {stats['std']:.6f}"
            )

        print("\nCombined Confusion Matrix:")

        print(
            np.array(
                summary["combined_confusion_matrix"]
            )
        )

    print("\nRun coverage verification: PASS")
    print("Results saved:", output_path)

    print("\nCROSS-VALIDATION COMPLETED")


if __name__ == "__main__":

    main()
