
import unittest
import io

from contextlib import redirect_stdout

import numpy as np
import pandas as pd

from prepare_sensor_data import prepare_sensor_data


def make_test_dataset(n_runs=10):

    rng = np.random.default_rng(42)

    sensors = [
        ("temperature", "C", 25.0),
        ("pressure", "bar", 4.0),
        ("water-flow", "L/min", 30.0)
    ]

    records = []

    for run in range(n_runs):

        for sensor_type, unit, baseline in sensors:

            for i in range(100):

                is_attack = 40 <= i < 70

                value = baseline + rng.normal(0, 0.1)

                if is_attack:
                    value += baseline * 0.5

                if i < 40:
                    sequence = "normal_01"
                elif i < 70:
                    sequence = "attack_01"
                else:
                    sequence = "normal_02"

                records.append({
                    "simulation_run_id": f"run_{run:02d}",
                    "sequence_id": (
                        f"{sensor_type}_{sequence}"
                    ),
                    "device_id": f"device_{sensor_type}",
                    "sensor_id": f"sensor_{sensor_type}",
                    "sensor_type": sensor_type,
                    "timestamp": 1700000000 + i,
                    "value": value,
                    "unit": unit,
                    "ground_truth_label": (
                        "attack" if is_attack else "normal"
                    ),
                    "attack_type": (
                        "spike" if is_attack else None
                    )
                })

    return pd.DataFrame(records)


def run_preparation(df):

    with redirect_stdout(io.StringIO()):
        return prepare_sensor_data(df)


class TestPrepareSensorData(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.dataset = make_test_dataset()

        cls.result = run_preparation(cls.dataset)

    # Test 1: Dataset size
    def test_dataset_size(self):

        self.assertEqual(
            len(self.dataset), 3000
        )

    # Test 2: Simulation run isolation
    def test_run_isolation(self):

        train_runs = self.result["train_runs"]
        test_runs = self.result["test_runs"]

        self.assertTrue(
            train_runs.isdisjoint(test_runs)
        )

        self.assertEqual(
            self.result["run_overlap"], 0
        )

    # Test 3: Sequence isolation
    def test_sequence_isolation(self):

        train_metadata = self.result["train_metadata"]
        test_metadata = self.result["test_metadata"]

        train_sequences = set(
            train_metadata[
                ["simulation_run_id", "sequence_id"]
            ].itertuples(index=False, name=None)
        )

        test_sequences = set(
            test_metadata[
                ["simulation_run_id", "sequence_id"]
            ].itertuples(index=False, name=None)
        )

        self.assertTrue(
            train_sequences.isdisjoint(test_sequences)
        )

        self.assertEqual(
            self.result["sequence_overlap"], 0
        )

    # Test 4: Expected group split
    def test_split_ratio(self):

        self.assertEqual(
            len(self.result["train_runs"]), 8
        )

        self.assertEqual(
            len(self.result["test_runs"]), 2
        )

    # Test 5: Both classes are available
    def test_class_coverage(self):

        self.assertEqual(
            set(self.result["y_train"].unique()),
            {0, 1}
        )

        self.assertEqual(
            set(self.result["y_test"].unique()),
            {0, 1}
        )

    # Test 6: All sensors are available
    def test_sensor_coverage(self):

        expected = {
            "temperature",
            "pressure",
            "water-flow"
        }

        self.assertEqual(
            set(
                self.result["train_metadata"][
                    "sensor_type"
                ].unique()
            ),
            expected
        )

        self.assertEqual(
            set(
                self.result["test_metadata"][
                    "sensor_type"
                ].unique()
            ),
            expected
        )

    # Test 7: Feature matrix dimensions
    def test_feature_dimensions(self):

        self.assertEqual(
            self.result["X_train"].shape,
            (1944, 22)
        )

        self.assertEqual(
            self.result["X_test"].shape,
            (486, 22)
        )

        self.assertEqual(
            len(self.result["feature_names"]),
            22
        )

    # Test 8: Feature order consistency
    def test_feature_consistency(self):

        self.assertEqual(
            list(self.result["X_train"].columns),
            list(self.result["X_test"].columns)
        )

        self.assertEqual(
            list(self.result["X_train"].columns),
            self.result["feature_names"]
        )

    # Test 9: Numerical feature integrity
    def test_finite_features(self):

        self.assertTrue(
            np.isfinite(
                self.result["X_train"].to_numpy()
            ).all()
        )

        self.assertTrue(
            np.isfinite(
                self.result["X_test"].to_numpy()
            ).all()
        )

    # Test 10: Reproducible split
    def test_reproducibility(self):

        repeated = run_preparation(self.dataset)

        self.assertEqual(
            self.result["train_runs"],
            repeated["train_runs"]
        )

        self.assertEqual(
            self.result["test_runs"],
            repeated["test_runs"]
        )

        pd.testing.assert_frame_equal(
            self.result["X_train"],
            repeated["X_train"]
        )

        pd.testing.assert_frame_equal(
            self.result["X_test"],
            repeated["X_test"]
        )

        pd.testing.assert_series_equal(
            self.result["y_train"],
            repeated["y_train"]
        )

        pd.testing.assert_series_equal(
            self.result["y_test"],
            repeated["y_test"]
        )

    # Test 11: Reject missing sequence identifiers
    def test_missing_sequence_column(self):

        df = self.dataset.drop(
            columns=["sequence_id"]
        )

        with self.assertRaises(ValueError):
            run_preparation(df)

    # Test 12: Reject missing run identifiers
    def test_missing_run_column(self):

        df = self.dataset.drop(
            columns=["simulation_run_id"]
        )

        with self.assertRaises(ValueError):
            run_preparation(df)

    # Test 13: Reject empty identifiers
    def test_empty_identifier(self):

        df = self.dataset.copy()

        df.loc[df[df['ground_truth_label'] == 'attack'].index[0], 'sequence_id'] = ''

        with self.assertRaises(ValueError):
            run_preparation(df)

    def test_normal_without_sequence_id(self):
        df = self.dataset.copy()
        df.loc[df['ground_truth_label'] == 'normal', 'sequence_id'] = None
        result = run_preparation(df)
        self.assertEqual(result['run_overlap'], 0)
        self.assertEqual(result['sequence_overlap'], 0)

    def test_empty_run_identifier(self):
        for index in (0, 40):
            for value in (None, str(), chr(32)):
                with self.subTest(index=index, value=value):
                    df = self.dataset.copy()
                    df.loc[index, 'simulation_run_id'] = value
                    with self.assertRaises(ValueError):
                        run_preparation(df)

    def test_missing_attack_sequence_id(self):
        for value in (None, str(), chr(32)):
            with self.subTest(value=value):
                df = self.dataset.copy()
                df.loc[40, 'sequence_id'] = value
                with self.assertRaises(ValueError):
                    run_preparation(df)

    # Test 14: Reject insufficient simulation runs
    def test_insufficient_runs(self):

        df = make_test_dataset(n_runs=4)

        with self.assertRaises(ValueError):
            run_preparation(df)

    # Test 15: Reject single-class datasets
    def test_single_class(self):

        df = self.dataset.copy()

        df["ground_truth_label"] = "normal"

        with self.assertRaises(ValueError):
            run_preparation(df)

    # Test 16: Reject duplicate records
    def test_duplicate_records(self):

        df = pd.concat(
            [
                self.dataset,
                self.dataset.iloc[[0]]
            ],
            ignore_index=True
        )

        with self.assertRaises(ValueError):
            run_preparation(df)

    # Test 17: Reject missing attack types
    def test_missing_attack_type(self):

        df = self.dataset.copy()

        attack_index = df[
            df["ground_truth_label"] == "attack"
        ].index[0]

        df.loc[attack_index, "attack_type"] = None

        with self.assertRaises(ValueError):
            run_preparation(df)

    # Test 18: Exclude metadata from model inputs
    def test_metadata_exclusion(self):

        forbidden = [
            "simulation_run_id",
            "sequence_id",
            "ground_truth_label",
            "attack_type",
            "timestamp",
            "device_id",
            "sensor_id"
        ]

        for column in forbidden:

            self.assertNotIn(
                column,
                self.result["X_train"].columns
            )

            self.assertNotIn(
                column,
                self.result["X_test"].columns
            )


if __name__ == "__main__":

    unittest.main(verbosity=2)
