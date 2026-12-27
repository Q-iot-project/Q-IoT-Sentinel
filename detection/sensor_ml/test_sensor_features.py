
import unittest
import io

from contextlib import redirect_stdout

import numpy as np
import pandas as pd

from extract_sensor_features import extract_features


def make_sensor_data(
    values,
    sensor_type="temperature",
    device_id="device01",
    sensor_id="sensor01",
    run_id="run01",
    start_time=1700000000
):

    values = np.asarray(values, dtype=float)

    units = {
        "temperature": "C",
        "pressure": "bar",
        "water-flow": "L/min"
    }

    return pd.DataFrame({
        "device_id": device_id,
        "sensor_id": sensor_id,
        "sensor_type": sensor_type,
        "simulation_run_id": run_id,
        "timestamp": (
            start_time + np.arange(len(values))
        ),
        "value": values,
        "unit": units[sensor_type],
        "ground_truth_label": "normal",
        "attack_type": None
    })


def run_extraction(df):

    # Suppress extraction output during tests.
    with redirect_stdout(io.StringIO()):
        return extract_features(df)


class TestSensorFeatures(unittest.TestCase):

    # Test 1: Feature count and warm-up removal
    def test_feature_count(self):

        df = make_sensor_data(
            np.arange(1, 31)
        )

        X, y, metadata, names = run_extraction(df)

        self.assertEqual(X.shape, (11, 22))
        self.assertEqual(len(names), 22)
        self.assertEqual(len(y), 11)
        self.assertEqual(len(metadata), 11)
        self.assertEqual(X.isna().sum().sum(), 0)

    # Test 2: Basic feature calculations
    def test_basic_features(self):

        df = make_sensor_data(
            np.arange(1, 31)
        )

        X, _, _, _ = run_extraction(df)

        row = X.iloc[0]

        self.assertEqual(
            row["current_value"], 20
        )

        self.assertEqual(
            row["previous_value"], 19
        )

        self.assertEqual(
            row["value_difference"], 1
        )

        self.assertEqual(
            row["absolute_difference"], 1
        )

    # Test 3: Rolling feature calculations
    def test_rolling_features(self):

        df = make_sensor_data(
            np.arange(1, 31)
        )

        X, _, _, _ = run_extraction(df)

        row = X.iloc[0]

        for window in [5, 10, 20]:

            expected = np.arange(
                21 - window, 21
            )

            self.assertAlmostEqual(
                row[f"rolling_mean_{window}"],
                np.mean(expected)
            )

            self.assertAlmostEqual(
                row[f"rolling_std_{window}"],
                np.std(expected, ddof=0)
            )

            self.assertAlmostEqual(
                row[f"rolling_min_{window}"],
                np.min(expected)
            )

            self.assertAlmostEqual(
                row[f"rolling_max_{window}"],
                np.max(expected)
            )

            self.assertAlmostEqual(
                row[f"rolling_range_{window}"],
                np.max(expected)
                - np.min(expected)
            )

    # Test 4: No future information
    def test_no_future_leakage(self):

        original = make_sensor_data(
            np.arange(1, 41)
        )

        modified = original.copy()

        # Change only future readings.
        modified.loc[30:, "value"] = 9999

        X_original, _, meta_original, _ = (
            run_extraction(original)
        )

        X_modified, _, meta_modified, _ = (
            run_extraction(modified)
        )

        cutoff = original.loc[29, "timestamp"]

        past_original = X_original.loc[
            meta_original["timestamp"] <= cutoff
        ]

        past_modified = X_modified.loc[
            meta_modified["timestamp"] <= cutoff
        ]

        pd.testing.assert_frame_equal(
            past_original,
            past_modified
        )

    # Test 5: Independent sensor streams
    def test_sensor_isolation(self):

        temperature = make_sensor_data(
            np.full(30, 25.0)
        )

        pressure = make_sensor_data(
            np.full(30, 4.0),
            sensor_type="pressure",
            device_id="device02",
            sensor_id="sensor02"
        )

        combined = pd.concat(
            [temperature, pressure],
            ignore_index=True
        )

        X, _, metadata, _ = (
            run_extraction(combined)
        )

        self.assertEqual(len(X), 22)

        temp_rows = X.loc[
            metadata["sensor_type"]
            == "temperature"
        ]

        pressure_rows = X.loc[
            metadata["sensor_type"]
            == "pressure"
        ]

        self.assertTrue(
            (temp_rows["rolling_mean_20"] == 25).all()
        )

        self.assertTrue(
            (pressure_rows["rolling_mean_20"] == 4).all()
        )

    # Test 6: Independent simulation runs
    def test_simulation_run_isolation(self):

        run1 = make_sensor_data(
            np.full(30, 25.0),
            run_id="run01"
        )

        run2 = make_sensor_data(
            np.full(30, 100.0),
            run_id="run02"
        )

        combined = pd.concat(
            [run1, run2],
            ignore_index=True
        )

        X, _, metadata, _ = (
            run_extraction(combined)
        )

        self.assertEqual(len(X), 22)

        run1_features = X.loc[
            metadata["simulation_run_id"]
            == "run01"
        ]

        run2_features = X.loc[
            metadata["simulation_run_id"]
            == "run02"
        ]

        self.assertTrue(
            (
                run1_features["rolling_mean_20"]
                == 25
            ).all()
        )

        self.assertTrue(
            (
                run2_features["rolling_mean_20"]
                == 100
            ).all()
        )

    # Test 7: Reset windows after a sampling gap
    def test_sampling_gap(self):

        df = make_sensor_data(
            np.arange(1, 51)
        )

        # Create a gap after the first 25 readings.
        df.loc[25:, "timestamp"] += 10

        X, _, metadata, _ = (
            run_extraction(df)
        )

        # Two segments of 25 readings.
        # Each segment loses 19 warm-up readings.
        self.assertEqual(len(X), 12)

        second_segment = X.loc[
            metadata["_segment_id"] == 2
        ]

        self.assertEqual(
            len(second_segment), 6
        )

        self.assertEqual(
            second_segment.iloc[0]["current_value"],
            45
        )

        self.assertAlmostEqual(
            second_segment.iloc[0]["rolling_mean_20"],
            35.5
        )

    # Test 8: Labels and metadata are not features
    def test_label_exclusion(self):

        df = make_sensor_data(
            np.arange(1, 31)
        )

        X, _, _, names = run_extraction(df)

        forbidden_columns = [
            "ground_truth_label",
            "attack_type",
            "sequence_id",
            "simulation_run_id",
            "device_id",
            "sensor_id",
            "timestamp"
        ]

        for column in forbidden_columns:

            self.assertNotIn(column, names)
            self.assertNotIn(column, X.columns)

    # Test 9: Changing labels does not change features
    def test_label_independence(self):

        original = make_sensor_data(
            np.arange(1, 31)
        )

        modified = original.copy()

        modified["ground_truth_label"] = "attack"
        modified["attack_type"] = "spike"

        X_original, y_original, _, _ = (
            run_extraction(original)
        )

        X_modified, y_modified, _, _ = (
            run_extraction(modified)
        )

        pd.testing.assert_frame_equal(
            X_original,
            X_modified
        )

        self.assertTrue(
            (y_original == 0).all()
        )

        self.assertTrue(
            (y_modified == 1).all()
        )

    # Test 10: Reject invalid sensor values
    def test_invalid_values(self):

        df = make_sensor_data(
            np.arange(1, 31)
        )

        df.loc[10, "value"] = np.inf

        with self.assertRaises(ValueError):
            run_extraction(df)

    # Test 11: Reject duplicate timestamps
    def test_duplicate_timestamps(self):

        df = make_sensor_data(
            np.arange(1, 31)
        )

        df.loc[10, "timestamp"] = (
            df.loc[9, "timestamp"]
        )

        with self.assertRaises(ValueError):
            run_extraction(df)

    # Test 12: Reject inconsistent measurement units
    def test_inconsistent_units(self):

        df = make_sensor_data(
            np.arange(1, 31)
        )

        df.loc[10, "unit"] = "F"

        with self.assertRaises(ValueError):
            run_extraction(df)

    # Test 13: Reject insufficient window history
    def test_insufficient_history(self):

        df = make_sensor_data(
            np.arange(1, 20)
        )

        with self.assertRaises(ValueError):
            run_extraction(df)

    # Test 14: Support unlabeled inference data
    def test_unlabeled_data(self):

        df = make_sensor_data(
            np.arange(1, 31)
        )

        df = df.drop(columns=[
            "ground_truth_label",
            "attack_type"
        ])

        X, y, _, _ = run_extraction(df)

        self.assertEqual(X.shape, (11, 22))
        self.assertIsNone(y)

    # Test 15: Sensor type encoding
    def test_sensor_encoding(self):

        df = make_sensor_data(
            np.arange(1, 31),
            sensor_type="water-flow"
        )

        X, _, _, _ = run_extraction(df)

        self.assertTrue(
            (X["sensor_water_flow"] == 1).all()
        )

        self.assertTrue(
            (X["sensor_temperature"] == 0).all()
        )

        self.assertTrue(
            (X["sensor_pressure"] == 0).all()
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
