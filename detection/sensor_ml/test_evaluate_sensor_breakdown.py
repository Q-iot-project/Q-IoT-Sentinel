
import unittest

import pandas as pd

from evaluate_sensor_breakdown import evaluate_breakdown


class TestEvaluateSensorBreakdown(unittest.TestCase):

    def setUp(self):

        self.metadata = pd.DataFrame({
            "sensor_type": [
                "temperature",
                "temperature",
                "pressure",
                "pressure",
                "water-flow",
                "water-flow",
            ],
            "attack_type": [
                None,
                "spike",
                None,
                "gradual_drift",
                None,
                "spike",
            ],
        })

        self.y_true = [0, 1, 0, 1, 0, 1]
        self.y_pred = [0, 1, 0, 0, 1, 1]

    def evaluate(self):

        return evaluate_breakdown(
            self.y_true,
            self.y_pred,
            self.metadata,
        )

    def test_overall_accuracy(self):

        result = self.evaluate()

        self.assertAlmostEqual(
            result["overall"]["accuracy"],
            4 / 6,
        )

    def test_overall_confusion_matrix(self):

        result = self.evaluate()

        self.assertEqual(
            result["overall"]["confusion_matrix"],
            [[2, 1], [1, 2]],
        )

    def test_per_sensor_accuracy(self):

        result = self.evaluate()["per_sensor"]

        self.assertEqual(
            result["temperature"]["accuracy"], 1.0
        )

        self.assertEqual(
            result["pressure"]["accuracy"], 0.5
        )

        self.assertEqual(
            result["water-flow"]["accuracy"], 0.5
        )

    def test_per_sensor_false_positive_rate(self):

        result = self.evaluate()["per_sensor"]

        self.assertEqual(
            result["temperature"]["false_positive_rate"],
            0.0,
        )

        self.assertEqual(
            result["water-flow"]["false_positive_rate"],
            1.0,
        )

    def test_anomaly_detection_rate(self):

        result = self.evaluate()["per_anomaly"]

        self.assertEqual(
            result["spike"]["total_attacks"], 2
        )

        self.assertEqual(
            result["spike"]["detected_attacks"], 2
        )

        self.assertEqual(
            result["spike"]["detection_rate"], 1.0
        )

    def test_missed_anomaly(self):

        result = self.evaluate()["per_anomaly"]

        self.assertEqual(
            result["gradual_drift"]["missed_attacks"],
            1,
        )

        self.assertEqual(
            result["gradual_drift"]["miss_rate"],
            1.0,
        )

    def test_sensor_anomaly_combination(self):

        result = self.evaluate()["per_sensor_anomaly"]

        self.assertEqual(
            result["temperature"]["spike"]["detection_rate"],
            1.0,
        )

        self.assertEqual(
            result["pressure"]["gradual_drift"]["detection_rate"],
            0.0,
        )

    def test_empty_sensor_anomaly_combination(self):

        result = self.evaluate()["per_sensor_anomaly"]

        metrics = result["pressure"]["spike"]

        self.assertEqual(metrics["total_attacks"], 0)
        self.assertIsNone(metrics["detection_rate"])
        self.assertIsNone(metrics["miss_rate"])

    def test_missing_sensor_samples(self):

        result = evaluate_breakdown(
            [0, 1],
            [0, 1],
            self.metadata.iloc[:2],
        )

        self.assertEqual(
            result["per_sensor"]["pressure"]["status"],
            "no_samples",
        )

    def test_no_attack_samples(self):

        metadata = pd.DataFrame({
            "sensor_type": ["temperature", "temperature"],
            "attack_type": [None, None],
        })

        result = evaluate_breakdown(
            [0, 0],
            [0, 1],
            metadata,
        )

        self.assertEqual(result["per_anomaly"], {})

        metrics = result["per_sensor"]["temperature"]

        self.assertIsNone(metrics["recall"])
        self.assertIsNone(metrics["f1_score"])
        self.assertIsNone(metrics["balanced_accuracy"])

    def test_no_normal_samples(self):

        metadata = pd.DataFrame({
            "sensor_type": ["pressure", "pressure"],
            "attack_type": ["spike", "spike"],
        })

        result = evaluate_breakdown(
            [1, 1],
            [1, 0],
            metadata,
        )

        metrics = result["per_sensor"]["pressure"]

        self.assertIsNone(
            metrics["false_positive_rate"]
        )

        self.assertEqual(metrics["recall"], 0.5)

    def test_no_positive_predictions(self):

        result = evaluate_breakdown(
            self.y_true,
            [0] * 6,
            self.metadata,
        )

        self.assertIsNone(
            result["per_sensor"]["temperature"]["precision"]
        )

    def test_length_mismatch(self):

        with self.assertRaises(ValueError):

            evaluate_breakdown(
                self.y_true,
                [0, 1],
                self.metadata,
            )

    def test_invalid_ground_truth(self):

        with self.assertRaises(ValueError):

            evaluate_breakdown(
                [0, 1, 0, 2, 0, 1],
                self.y_pred,
                self.metadata,
            )

    def test_invalid_prediction(self):

        with self.assertRaises(ValueError):

            evaluate_breakdown(
                self.y_true,
                [0, 1, 0, 3, 1, 1],
                self.metadata,
            )

    def test_missing_metadata_column(self):

        metadata = self.metadata.drop(
            columns=["attack_type"]
        )

        with self.assertRaises(ValueError):

            evaluate_breakdown(
                self.y_true,
                self.y_pred,
                metadata,
            )

    def test_missing_attack_type(self):

        metadata = self.metadata.copy()
        metadata.loc[1, "attack_type"] = None

        with self.assertRaises(ValueError):

            evaluate_breakdown(
                self.y_true,
                self.y_pred,
                metadata,
            )

    def test_empty_attack_type(self):

        metadata = self.metadata.copy()
        metadata.loc[1, "attack_type"] = "   "

        with self.assertRaises(ValueError):

            evaluate_breakdown(
                self.y_true,
                self.y_pred,
                metadata,
            )

    def test_invalid_sensor_type(self):

        metadata = self.metadata.copy()
        metadata.loc[0, "sensor_type"] = "unknown"

        with self.assertRaises(ValueError):

            evaluate_breakdown(
                self.y_true,
                self.y_pred,
                metadata,
            )

    def test_empty_evaluation_data(self):

        with self.assertRaises(ValueError):

            evaluate_breakdown(
                [],
                [],
                self.metadata.iloc[:0],
            )

    def test_metadata_not_modified(self):

        original = self.metadata.copy(deep=True)

        self.evaluate()

        pd.testing.assert_frame_equal(
            self.metadata,
            original,
        )

    def test_non_default_metadata_index(self):

        metadata = self.metadata.copy()
        metadata.index = [10, 20, 30, 40, 50, 60]

        result = evaluate_breakdown(
            self.y_true,
            self.y_pred,
            metadata,
        )

        self.assertAlmostEqual(
            result["overall"]["accuracy"],
            4 / 6,
        )

        self.assertEqual(
            result["per_anomaly"]["spike"]["detection_rate"],
            1.0,
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
