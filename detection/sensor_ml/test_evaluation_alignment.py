
import unittest

import pandas as pd

from train_sensor_models import (
    validate_evaluation_alignment
)


class TestEvaluationAlignment(unittest.TestCase):

    def setUp(self):

        self.X = pd.DataFrame({
            "current_value": [25.0, 30.0, 40.0],
            "previous_value": [24.0, 25.0, 30.0]
        }, index=[19, 20, 21])

        self.y = pd.Series(
            [0, 0, 1],
            index=[19, 20, 21]
        )

        self.metadata = self.X.copy()

        self.metadata["ground_truth_label"] = [
            "normal",
            "normal",
            "attack"
        ]

    def test_valid_alignment(self):

        self.assertTrue(
            validate_evaluation_alignment(
                self.X,
                self.y,
                self.metadata
            )
        )

    def test_length_mismatch(self):

        with self.assertRaisesRegex(
            ValueError, "length mismatch"
        ):

            validate_evaluation_alignment(
                self.X,
                self.y.iloc[:2],
                self.metadata
            )

    def test_duplicate_feature_indices(self):

        X = self.X.copy()
        X.index = [19, 19, 21]

        with self.assertRaisesRegex(
            ValueError, "Duplicate evaluation indices"
        ):

            validate_evaluation_alignment(
                X,
                self.y,
                self.metadata
            )

    def test_duplicate_label_indices(self):

        y = self.y.copy()
        y.index = [19, 19, 21]

        with self.assertRaisesRegex(
            ValueError, "Duplicate evaluation indices"
        ):

            validate_evaluation_alignment(
                self.X,
                y,
                self.metadata
            )

    def test_duplicate_metadata_indices(self):

        metadata = self.metadata.copy()
        metadata.index = [19, 19, 21]

        with self.assertRaisesRegex(
            ValueError, "Duplicate evaluation indices"
        ):

            validate_evaluation_alignment(
                self.X,
                self.y,
                metadata
            )

    def test_label_index_mismatch(self):

        y = self.y.copy()
        y.index = [21, 20, 19]

        with self.assertRaisesRegex(
            ValueError, "Evaluation index mismatch"
        ):

            validate_evaluation_alignment(
                self.X,
                y,
                self.metadata
            )

    def test_metadata_order_mismatch(self):

        metadata = self.metadata.iloc[::-1]

        with self.assertRaisesRegex(
            ValueError, "Evaluation index mismatch"
        ):

            validate_evaluation_alignment(
                self.X,
                self.y,
                metadata
            )

    def test_feature_value_mismatch(self):

        metadata = self.metadata.copy()

        metadata.loc[19, "current_value"] = 999.0

        with self.assertRaisesRegex(
            ValueError, "Metadata feature values mismatch"
        ):

            validate_evaluation_alignment(
                self.X,
                self.y,
                metadata
            )

    def test_ground_truth_mismatch(self):

        metadata = self.metadata.copy()

        metadata.loc[19, "ground_truth_label"] = "attack"

        with self.assertRaisesRegex(
            ValueError, "Ground-truth label mismatch"
        ):

            validate_evaluation_alignment(
                self.X,
                self.y,
                metadata
            )

    def test_invalid_ground_truth_label(self):

        metadata = self.metadata.copy()

        metadata.loc[19, "ground_truth_label"] = "unknown"

        with self.assertRaisesRegex(
            ValueError, "Ground-truth label mismatch"
        ):

            validate_evaluation_alignment(
                self.X,
                self.y,
                metadata
            )

    def test_reordered_values_with_matching_indices(self):

        metadata = self.metadata.iloc[::-1].copy()
        metadata.index = self.X.index

        with self.assertRaisesRegex(
            ValueError, "Metadata feature values mismatch"
        ):

            validate_evaluation_alignment(
                self.X,
                self.y,
                metadata
            )

    def test_inputs_not_modified(self):

        X_original = self.X.copy(deep=True)
        y_original = self.y.copy(deep=True)
        metadata_original = self.metadata.copy(deep=True)

        validate_evaluation_alignment(
            self.X,
            self.y,
            self.metadata
        )

        pd.testing.assert_frame_equal(
            self.X,
            X_original
        )

        pd.testing.assert_series_equal(
            self.y,
            y_original
        )

        pd.testing.assert_frame_equal(
            self.metadata,
            metadata_original
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
