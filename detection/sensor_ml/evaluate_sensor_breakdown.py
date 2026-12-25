
import numpy as np
import pandas as pd

from train_sensor_models import calculate_metrics


SENSOR_TYPES = (
    "temperature",
    "pressure",
    "water-flow",
)


def evaluate_breakdown(y_true, y_pred, metadata):

    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)

    if y_true.ndim != 1 or y_pred.ndim != 1:
        raise ValueError("Labels must be one-dimensional.")

    if not isinstance(metadata, pd.DataFrame):
        raise TypeError("Metadata must be a pandas DataFrame.")

    if not (
        len(y_true) == len(y_pred) == len(metadata)
    ):
        raise ValueError(
            "Labels, predictions and metadata must have equal lengths."
        )

    if len(y_true) == 0:
        raise ValueError("Evaluation data cannot be empty.")

    if not np.isin(y_true, [0, 1]).all():
        raise ValueError("Invalid ground-truth labels.")

    if not np.isin(y_pred, [0, 1]).all():
        raise ValueError("Invalid predicted labels.")

    required_columns = {
        "sensor_type",
        "attack_type",
    }

    missing = required_columns - set(metadata.columns)

    if missing:
        raise ValueError(
            f"Missing metadata columns: {sorted(missing)}"
        )

    data = metadata.copy().reset_index(drop=True)

    data["actual_label"] = y_true
    data["predicted_label"] = y_pred

    if not data["sensor_type"].isin(SENSOR_TYPES).all():
        raise ValueError("Invalid sensor type.")

    attack_mask = data["actual_label"] == 1

    attack_types = data.loc[attack_mask, "attack_type"]

    if (
        attack_types.isna().any()
        or attack_types.astype(str).str.strip().eq("").any()
    ):
        raise ValueError("Missing attack type for attack records.")

    results = {
        "overall": calculate_metrics(y_true, y_pred),
        "per_sensor": {},
        "per_anomaly": {},
        "per_sensor_anomaly": {},
    }

    # Evaluation for each sensor type.
    for sensor in SENSOR_TYPES:

        subset = data[data["sensor_type"] == sensor]

        if subset.empty:
            results["per_sensor"][sensor] = {
                "status": "no_samples",
                "total_samples": 0,
            }
            continue

        actual = subset["actual_label"]
        predicted = subset["predicted_label"]

        metrics = calculate_metrics(actual, predicted)

        metrics["total_samples"] = int(len(subset))
        metrics["normal_samples"] = int((actual == 0).sum())
        metrics["attack_samples"] = int((actual == 1).sum())

        metrics["both_classes_present"] = bool(
            actual.nunique() == 2
        )

        if not metrics["both_classes_present"]:
            metrics["balanced_accuracy"] = None

        if metrics["attack_samples"] == 0:
            metrics["recall"] = None
            metrics["f1_score"] = None

        if int((predicted == 1).sum()) == 0:
            metrics["precision"] = None

        results["per_sensor"][sensor] = metrics

    # Evaluate detection of actual attack records.
    attacks = data[data["actual_label"] == 1]

    def anomaly_metrics(subset):

        total = len(subset)

        if total == 0:
            return {
                "total_attacks": 0,
                "detected_attacks": 0,
                "missed_attacks": 0,
                "detection_rate": None,
                "miss_rate": None,
            }

        detected = int(
            (subset["predicted_label"] == 1).sum()
        )

        missed = total - detected

        return {
            "total_attacks": int(total),
            "detected_attacks": detected,
            "missed_attacks": int(missed),
            "detection_rate": float(detected / total),
            "miss_rate": float(missed / total),
        }

    anomaly_types = sorted(
        attacks["attack_type"].unique()
    )

    # Evaluation for each observed anomaly type.
    for anomaly in anomaly_types:

        subset = attacks[
            attacks["attack_type"] == anomaly
        ]

        results["per_anomaly"][str(anomaly)] = (
            anomaly_metrics(subset)
        )

    # Evaluation for each sensor-anomaly combination.
    for sensor in SENSOR_TYPES:

        results["per_sensor_anomaly"][sensor] = {}

        for anomaly in anomaly_types:

            subset = attacks[
                (attacks["sensor_type"] == sensor)
                & (attacks["attack_type"] == anomaly)
            ]

            results["per_sensor_anomaly"][sensor][
                str(anomaly)
            ] = anomaly_metrics(subset)

    return results
