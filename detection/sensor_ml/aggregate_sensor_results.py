
import numpy as np


SENSOR_TYPES = (
    "temperature",
    "pressure",
    "water-flow"
)


def safe_divide(numerator, denominator):

    if denominator == 0:
        return None

    return float(numerator / denominator)


def metrics_from_confusion_matrix(matrix):

    matrix = np.asarray(matrix)

    if matrix.shape != (2, 2):
        raise ValueError(
            "Expected a 2x2 confusion matrix."
        )

    if (
        not np.isfinite(matrix).all()
        or (matrix < 0).any()
        or not np.equal(matrix, np.floor(matrix)).all()
    ):
        raise ValueError(
            "Invalid confusion matrix counts."
        )

    tn, fp, fn, tp = map(int, matrix.ravel())

    total = tn + fp + fn + tp

    normal_samples = tn + fp
    attack_samples = tp + fn

    accuracy = safe_divide(
        tn + tp, total
    )

    precision = safe_divide(
        tp, tp + fp
    )

    recall = safe_divide(
        tp, tp + fn
    )

    specificity = safe_divide(
        tn, tn + fp
    )

    fpr = safe_divide(
        fp, fp + tn
    )

    f1 = (
        safe_divide(
            2 * tp,
            2 * tp + fp + fn
        )
        if attack_samples > 0
        else None
    )

    balanced_accuracy = None

    if recall is not None and specificity is not None:

        balanced_accuracy = float(
            (recall + specificity) / 2
        )

    return {
        "total_samples": total,
        "normal_samples": normal_samples,
        "attack_samples": attack_samples,
        "true_negatives": tn,
        "false_positives": fp,
        "false_negatives": fn,
        "true_positives": tp,
        "accuracy": accuracy,
        "balanced_accuracy": balanced_accuracy,
        "precision": precision,
        "recall": recall,
        "specificity": specificity,
        "f1_score": f1,
        "false_positive_rate": fpr,
        "confusion_matrix": matrix.astype(int).tolist()
    }


def aggregate_anomaly_counts(records):

    total = 0
    detected = 0
    missed = 0

    for record in records:

        counts = [
            record["total_attacks"],
            record["detected_attacks"],
            record["missed_attacks"]
        ]

        if any(
            not isinstance(v, (int, np.integer))
            or v < 0
            for v in counts
        ):
            raise ValueError(
                "Invalid anomaly counts."
            )

        if counts[0] != counts[1] + counts[2]:
            raise ValueError(
                "Inconsistent anomaly counts."
            )

        total += counts[0]
        detected += counts[1]
        missed += counts[2]

    return {
        "total_attacks": int(total),
        "detected_attacks": int(detected),
        "missed_attacks": int(missed),
        "detection_rate": safe_divide(
            detected, total
        ),
        "miss_rate": safe_divide(
            missed, total
        )
    }


def sum_confusion_matrices(matrices):

    combined = np.zeros(
        (2, 2),
        dtype=np.int64
    )

    for matrix in matrices:

        validated = metrics_from_confusion_matrix(
            matrix
        )

        combined += np.asarray(
            validated["confusion_matrix"],
            dtype=np.int64
        )

    return combined


def aggregate_model_results(folds, model_name):

    if not folds:
        raise ValueError(
            "No cross-validation folds provided."
        )

    details = []

    tested_runs = set()

    for fold in folds:

        runs = fold["testing_runs"]

        if not runs:
            raise ValueError(
                "Missing testing runs."
            )

        if (
            len(runs) != len(set(runs))
            or tested_runs.intersection(runs)
        ):
            raise ValueError(
                "Repeated testing run detected."
            )

        tested_runs.update(runs)

        model_results = fold["models"][model_name]

        detail = model_results["detailed_evaluation"]

        if (
            detail["overall"]["confusion_matrix"]
            != model_results["confusion_matrix"]
        ):
            raise ValueError(
                "Overall confusion matrix mismatch."
            )

        details.append(detail)

    overall_matrix = sum_confusion_matrices([
        detail["overall"]["confusion_matrix"]
        for detail in details
    ])

    results = {
        "aggregation_method": "Pooled sample counts",
        "number_of_folds": len(folds),
        "number_of_tested_runs": len(tested_runs),
        "overall": metrics_from_confusion_matrix(
            overall_matrix
        ),
        "per_sensor": {},
        "per_anomaly": {},
        "per_sensor_anomaly": {}
    }

    for sensor in SENSOR_TYPES:

        matrices = []

        for detail in details:

            sensor_result = detail["per_sensor"][sensor]

            if sensor_result.get("status") == "no_samples":
                continue

            matrices.append(
                sensor_result["confusion_matrix"]
            )

        combined = sum_confusion_matrices(
            matrices
        )

        results["per_sensor"][sensor] = (
            metrics_from_confusion_matrix(combined)
        )

    anomaly_types = sorted({
        anomaly
        for detail in details
        for anomaly in detail["per_anomaly"]
    })

    for anomaly in anomaly_types:

        records = [
            detail["per_anomaly"][anomaly]
            for detail in details
            if anomaly in detail["per_anomaly"]
        ]

        results["per_anomaly"][anomaly] = (
            aggregate_anomaly_counts(records)
        )

    for sensor in SENSOR_TYPES:

        results["per_sensor_anomaly"][sensor] = {}

        for anomaly in anomaly_types:

            records = []

            for detail in details:

                sensor_results = (
                    detail["per_sensor_anomaly"][sensor]
                )

                if anomaly in sensor_results:

                    records.append(
                        sensor_results[anomaly]
                    )

            results["per_sensor_anomaly"][sensor][anomaly] = (
                aggregate_anomaly_counts(records)
            )

    sensor_matrix = sum_confusion_matrices([
        result["confusion_matrix"]
        for result in results["per_sensor"].values()
    ])

    if not np.array_equal(
        sensor_matrix,
        overall_matrix
    ):
        raise ValueError(
            "Pooled sensor confusion matrix mismatch."
        )

    anomaly_total = sum(
        result["total_attacks"]
        for result in results["per_anomaly"].values()
    )

    anomaly_detected = sum(
        result["detected_attacks"]
        for result in results["per_anomaly"].values()
    )

    anomaly_missed = sum(
        result["missed_attacks"]
        for result in results["per_anomaly"].values()
    )

    if (
        anomaly_total != results["overall"]["attack_samples"]
        or anomaly_detected != results["overall"]["true_positives"]
        or anomaly_missed != results["overall"]["false_negatives"]
    ):
        raise ValueError(
            "Pooled anomaly counts mismatch."
        )

    for sensor in SENSOR_TYPES:

        sensor_metrics = results["per_sensor"][sensor]

        records = list(
            results["per_sensor_anomaly"][sensor].values()
        )

        combined = aggregate_anomaly_counts(records)

        if (
            combined["total_attacks"]
            != sensor_metrics["attack_samples"]
            or combined["detected_attacks"]
            != sensor_metrics["true_positives"]
            or combined["missed_attacks"]
            != sensor_metrics["false_negatives"]
        ):
            raise ValueError(
                f"Anomaly counts mismatch for {sensor}."
            )

    for anomaly in anomaly_types:

        combined = aggregate_anomaly_counts([
            results["per_sensor_anomaly"][sensor][anomaly]
            for sensor in SENSOR_TYPES
        ])

        if combined != results["per_anomaly"][anomaly]:
            raise ValueError(
                f"Sensor counts mismatch for {anomaly}."
            )

    results["consistency_verified"] = True

    return results


def aggregate_all_models(folds):

    if not folds:
        raise ValueError(
            "No cross-validation folds provided."
        )

    model_names = set(
        folds[0]["models"]
    )

    if not model_names:
        raise ValueError(
            "No models available."
        )

    for fold in folds:

        if set(fold["models"]) != model_names:
            raise ValueError(
                "Inconsistent models across folds."
            )

    return {
        model_name: aggregate_model_results(
            folds,
            model_name
        )
        for model_name in sorted(model_names)
    }
