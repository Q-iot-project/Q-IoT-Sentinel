
import unittest
from copy import deepcopy

from aggregate_sensor_results import (
    safe_divide,
    metrics_from_confusion_matrix,
    aggregate_anomaly_counts,
    aggregate_model_results,
    aggregate_all_models
)


def make_fold(run_id, matrix):

    metrics = metrics_from_confusion_matrix(matrix)

    attacks = {
        "total_attacks": metrics["attack_samples"],
        "detected_attacks": metrics["true_positives"],
        "missed_attacks": metrics["false_negatives"]
    }

    empty = {
        "total_attacks": 0,
        "detected_attacks": 0,
        "missed_attacks": 0
    }

    return {
        "testing_runs": [run_id],
        "models": {
            "Random Forest": {
                "confusion_matrix": matrix,
                "detailed_evaluation": {
                    "overall": metrics,
                    "per_sensor": {
                        "temperature": metrics,
                        "pressure": {
                            "status": "no_samples"
                        },
                        "water-flow": {
                            "status": "no_samples"
                        }
                    },
                    "per_anomaly": {
                        "spike": attacks
                    },
                    "per_sensor_anomaly": {
                        "temperature": {
                            "spike": attacks
                        },
                        "pressure": {
                            "spike": empty
                        },
                        "water-flow": {
                            "spike": empty
                        }
                    }
                }
            }
        }
    }


class TestAggregateSensorResults(unittest.TestCase):

    def setUp(self):

        self.folds = [
            make_fold("run_01", [[8, 2], [1, 9]]),
            make_fold("run_02", [[90, 10], [5, 95]])
        ]

    def test_safe_division(self):

        self.assertEqual(safe_divide(5, 10), 0.5)

    def test_zero_denominator(self):

        self.assertIsNone(safe_divide(5, 0))

    def test_confusion_matrix_counts(self):

        result = metrics_from_confusion_matrix(
            [[8, 2], [1, 9]]
        )

        self.assertEqual(result["total_samples"], 20)
        self.assertEqual(result["true_negatives"], 8)
        self.assertEqual(result["false_positives"], 2)
        self.assertEqual(result["false_negatives"], 1)
        self.assertEqual(result["true_positives"], 9)

    def test_accuracy(self):

        result = metrics_from_confusion_matrix(
            [[8, 2], [1, 9]]
        )

        self.assertAlmostEqual(
            result["accuracy"], 0.85
        )

    def test_precision_recall_f1(self):

        result = metrics_from_confusion_matrix(
            [[8, 2], [1, 9]]
        )

        self.assertAlmostEqual(
            result["precision"], 9 / 11
        )

        self.assertAlmostEqual(
            result["recall"], 9 / 10
        )

        self.assertAlmostEqual(
            result["f1_score"], 18 / 21
        )

    def test_false_positive_rate(self):

        result = metrics_from_confusion_matrix(
            [[8, 2], [1, 9]]
        )

        self.assertAlmostEqual(
            result["false_positive_rate"], 0.2
        )

    def test_balanced_accuracy(self):

        result = metrics_from_confusion_matrix(
            [[8, 2], [1, 9]]
        )

        self.assertAlmostEqual(
            result["balanced_accuracy"], 0.85
        )

    def test_invalid_matrix_shape(self):

        with self.assertRaises(ValueError):

            metrics_from_confusion_matrix([[1, 2]])

    def test_negative_matrix_counts(self):

        with self.assertRaises(ValueError):

            metrics_from_confusion_matrix(
                [[-1, 2], [1, 9]]
            )

    def test_fractional_matrix_counts(self):

        with self.assertRaises(ValueError):

            metrics_from_confusion_matrix(
                [[1.5, 2], [1, 9]]
            )

    def test_empty_confusion_matrix(self):

        result = metrics_from_confusion_matrix(
            [[0, 0], [0, 0]]
        )

        self.assertEqual(result["total_samples"], 0)
        self.assertIsNone(result["accuracy"])
        self.assertIsNone(result["precision"])
        self.assertIsNone(result["recall"])
        self.assertIsNone(result["f1_score"])

    def test_no_normal_samples(self):

        result = metrics_from_confusion_matrix(
            [[0, 0], [2, 8]]
        )

        self.assertIsNone(
            result["false_positive_rate"]
        )

        self.assertIsNone(
            result["balanced_accuracy"]
        )

    def test_no_attack_samples(self):

        result = metrics_from_confusion_matrix(
            [[8, 2], [0, 0]]
        )

        self.assertIsNone(result["recall"])
        self.assertIsNone(result["f1_score"])

    def test_anomaly_aggregation(self):

        result = aggregate_anomaly_counts([
            {
                "total_attacks": 10,
                "detected_attacks": 8,
                "missed_attacks": 2
            },
            {
                "total_attacks": 90,
                "detected_attacks": 81,
                "missed_attacks": 9
            }
        ])

        self.assertEqual(result["total_attacks"], 100)
        self.assertEqual(result["detected_attacks"], 89)
        self.assertEqual(result["missed_attacks"], 11)

        self.assertAlmostEqual(
            result["detection_rate"], 0.89
        )

        self.assertAlmostEqual(
            result["miss_rate"], 0.11
        )

    def test_empty_anomaly_records(self):

        result = aggregate_anomaly_counts([])

        self.assertEqual(result["total_attacks"], 0)
        self.assertIsNone(result["detection_rate"])
        self.assertIsNone(result["miss_rate"])

    def test_inconsistent_anomaly_counts(self):

        with self.assertRaises(ValueError):

            aggregate_anomaly_counts([
                {
                    "total_attacks": 10,
                    "detected_attacks": 8,
                    "missed_attacks": 5
                }
            ])

    def test_negative_anomaly_counts(self):

        with self.assertRaises(ValueError):

            aggregate_anomaly_counts([
                {
                    "total_attacks": 10,
                    "detected_attacks": 11,
                    "missed_attacks": -1
                }
            ])

    def test_pooled_confusion_matrix(self):

        result = aggregate_model_results(
            self.folds,
            "Random Forest"
        )

        self.assertEqual(
            result["overall"]["confusion_matrix"],
            [[98, 12], [6, 104]]
        )

        self.assertTrue(
            result["consistency_verified"]
        )

    def test_unequal_fold_sizes(self):

        result = aggregate_model_results(
            self.folds,
            "Random Forest"
        )

        expected_accuracy = 202 / 220

        self.assertAlmostEqual(
            result["overall"]["accuracy"],
            expected_accuracy
        )

        fold_mean = (0.85 + 0.925) / 2

        self.assertNotAlmostEqual(
            result["overall"]["accuracy"],
            fold_mean
        )

    def test_pooled_anomaly_counts(self):

        result = aggregate_model_results(
            self.folds,
            "Random Forest"
        )

        spike = result["per_anomaly"]["spike"]

        self.assertEqual(spike["total_attacks"], 110)
        self.assertEqual(spike["detected_attacks"], 104)
        self.assertEqual(spike["missed_attacks"], 6)

    def test_missing_sensor_samples(self):

        result = aggregate_model_results(
            self.folds,
            "Random Forest"
        )

        pressure = result["per_sensor"]["pressure"]

        self.assertEqual(pressure["total_samples"], 0)
        self.assertIsNone(pressure["accuracy"])

    def test_repeated_testing_run(self):

        folds = deepcopy(self.folds)

        folds[1]["testing_runs"] = ["run_01"]

        with self.assertRaisesRegex(
            ValueError,
            "Repeated testing run"
        ):

            aggregate_model_results(
                folds,
                "Random Forest"
            )

    def test_overall_matrix_mismatch(self):

        folds = deepcopy(self.folds)

        folds[0]["models"]["Random Forest"][
            "confusion_matrix"
        ] = [[1, 0], [0, 1]]

        with self.assertRaisesRegex(
            ValueError,
            "Overall confusion matrix mismatch"
        ):

            aggregate_model_results(
                folds,
                "Random Forest"
            )

    def test_sensor_matrix_mismatch(self):

        folds = deepcopy(self.folds)

        detail = folds[0]["models"]["Random Forest"][
            "detailed_evaluation"
        ]

        detail["per_sensor"]["temperature"] = (
            metrics_from_confusion_matrix(
                [[7, 2], [1, 9]]
            )
        )

        with self.assertRaisesRegex(
            ValueError,
            "Pooled sensor confusion matrix mismatch"
        ):

            aggregate_model_results(
                folds,
                "Random Forest"
            )

    def test_pooled_anomaly_mismatch(self):

        folds = deepcopy(self.folds)

        detail = folds[0]["models"]["Random Forest"][
            "detailed_evaluation"
        ]

        detail["per_anomaly"]["spike"] = {
            "total_attacks": 10,
            "detected_attacks": 8,
            "missed_attacks": 2
        }

        with self.assertRaisesRegex(
            ValueError,
            "Pooled anomaly counts mismatch"
        ):

            aggregate_model_results(
                folds,
                "Random Forest"
            )

    def test_empty_folds(self):

        with self.assertRaises(ValueError):

            aggregate_all_models([])

    def test_inconsistent_models(self):

        folds = deepcopy(self.folds)

        folds[1]["models"]["SVM"] = {}

        with self.assertRaisesRegex(
            ValueError,
            "Inconsistent models"
        ):

            aggregate_all_models(folds)

    def test_aggregate_all_models(self):

        folds = deepcopy(self.folds)

        for fold in folds:

            fold["models"]["SVM"] = deepcopy(
                fold["models"]["Random Forest"]
            )

        result = aggregate_all_models(folds)

        self.assertEqual(
            set(result),
            {"Random Forest", "SVM"}
        )

        self.assertTrue(
            result["Random Forest"]["consistency_verified"]
        )

        self.assertTrue(
            result["SVM"]["consistency_verified"]
        )

    def test_inputs_not_modified(self):

        original = deepcopy(self.folds)

        aggregate_all_models(self.folds)

        self.assertEqual(self.folds, original)


if __name__ == "__main__":

    unittest.main(verbosity=2)

