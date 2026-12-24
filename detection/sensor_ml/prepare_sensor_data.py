
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from sklearn.model_selection import GroupShuffleSplit

from extract_sensor_features import extract_features


ROOT = Path(__file__).resolve().parents[2]

RANDOM_STATE = 42
TEST_SIZE = 0.20
MAX_SPLIT_ATTEMPTS = 100

REQUIRED_COLUMNS = [
    "device_id",
    "sensor_id",
    "sensor_type",
    "timestamp",
    "value",
    "unit",
    "ground_truth_label",
    "attack_type",
    "sequence_id",
    "simulation_run_id"
]


def validate_dataset(df):

    if df.empty:
        raise ValueError("Dataset is empty.")

    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    # Attack type may be missing for normal readings.
    mandatory_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in ('attack_type', 'sequence_id')
    ]

    if df[mandatory_columns].isna().any().any():
        raise ValueError(
            "Missing values in mandatory columns."
        )

    for column in [
        "simulation_run_id"
    ]:

        if df[column].astype(str).str.strip().eq("").any():
            raise ValueError(
                f"Empty identifiers in {column}."
            )

    if set(df["ground_truth_label"].unique()) != {
        "normal", "attack"
    }:
        raise ValueError(
            "Dataset must contain normal and attack records."
        )

    if df.duplicated().any():
        raise ValueError(
            "Duplicate dataset rows detected."
        )

    attack_rows = df[
        df["ground_truth_label"] == "attack"
    ]

    for column in ('attack_type', 'sequence_id'):
        if attack_rows[column].isna().any() or attack_rows[column].astype(str).str.strip().eq(str()).any():
            raise ValueError(f'Attack records have missing or empty {column}.')

    # Require independent simulation runs.
    run_count = df["simulation_run_id"].nunique()

    if run_count < 5:
        raise ValueError(
            "At least five independent simulation runs "
            "are required by the current split policy."
        )

    print("Dataset validation: PASSED")
    print("Simulation runs:", run_count)


def get_sequence_keys(df):
    attack_rows = df[df['ground_truth_label'] == 'attack']
    return set(attack_rows[['simulation_run_id', 'sequence_id']].itertuples(index=False, name=None))


def contains_both_classes(df):

    return set(
        df["ground_truth_label"].unique()
    ) == {"normal", "attack"}


def has_sensor_coverage(df, expected_sensors):

    return set(
        df["sensor_type"].unique()
    ) == expected_sensors


def prepare_sensor_data(df):

    df = df.copy().reset_index(drop=True)

    print("=" * 65)
    print("Q-IoT Sentinel - Sensor Data Preparation")
    print("=" * 65)

    validate_dataset(df)

    expected_sensors = set(
        df["sensor_type"].unique()
    )

    groups = df["simulation_run_id"]

    splitter = GroupShuffleSplit(
        n_splits=MAX_SPLIT_ATTEMPTS,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE
    )

    selected_split = None

    # Split raw readings before feature extraction.
    for train_idx, test_idx in splitter.split(
        df,
        df["ground_truth_label"],
        groups=groups
    ):

        train_raw = df.iloc[train_idx].copy()
        test_raw = df.iloc[test_idx].copy()

        if not contains_both_classes(train_raw):
            continue

        if not contains_both_classes(test_raw):
            continue

        if not has_sensor_coverage(
            train_raw, expected_sensors
        ):
            continue

        if not has_sensor_coverage(
            test_raw, expected_sensors
        ):
            continue

        selected_split = (
            train_raw,
            test_raw
        )

        break

    if selected_split is None:
        raise ValueError(
            "No suitable group-based split was found."
        )

    train_raw, test_raw = selected_split

    # Verify simulation run isolation.
    train_runs = set(
        train_raw["simulation_run_id"]
    )

    test_runs = set(
        test_raw["simulation_run_id"]
    )

    run_overlap = train_runs.intersection(
        test_runs
    )

    if run_overlap:
        raise RuntimeError(
            "Simulation run leakage detected."
        )

    # Verify sequence isolation.
    train_sequences = get_sequence_keys(
        train_raw
    )

    test_sequences = get_sequence_keys(
        test_raw
    )

    sequence_overlap = (
        train_sequences.intersection(
            test_sequences
        )
    )

    if sequence_overlap:
        raise RuntimeError(
            "Sequence leakage detected."
        )

    print("\nRAW DATA SPLIT")
    print("-" * 50)

    print("Training records:", len(train_raw))
    print("Testing records:", len(test_raw))

    print("Training runs:", len(train_runs))
    print("Testing runs:", len(test_runs))

    print("Run overlap:", len(run_overlap))
    print("Sequence overlap:", len(sequence_overlap))

    print(
        "Actual test record percentage:",
        round(100 * len(test_raw) / len(df), 2)
    )

    # Extract features independently.
    print("\nTRAINING FEATURE EXTRACTION")

    X_train, y_train, train_metadata, train_names = (
        extract_features(train_raw)
    )

    print("\nTESTING FEATURE EXTRACTION")

    X_test, y_test, test_metadata, test_names = (
        extract_features(test_raw)
    )

    if train_names != test_names:
        raise RuntimeError(
            "Training and testing features do not match."
        )

    if set(y_train.unique()) != {0, 1}:
        raise ValueError(
            "Training features do not contain both classes."
        )

    if set(y_test.unique()) != {0, 1}:
        raise ValueError(
            "Testing features do not contain both classes."
        )

    if not has_sensor_coverage(
        train_metadata, expected_sensors
    ):
        raise ValueError(
            "Sensor coverage lost in training features."
        )

    if not has_sensor_coverage(
        test_metadata, expected_sensors
    ):
        raise ValueError(
            "Sensor coverage lost in testing features."
        )

    # Verify numerical feature integrity.
    if not np.isfinite(
        X_train.to_numpy(dtype=float)
    ).all():
        raise ValueError(
            "Invalid training features."
        )

    if not np.isfinite(
        X_test.to_numpy(dtype=float)
    ).all():
        raise ValueError(
            "Invalid testing features."
        )

    # Diagnostic: identical feature vectors.
    # Identical values alone do not prove leakage.
    train_hashes = set(
        pd.util.hash_pandas_object(
            X_train, index=False
        )
    )

    test_hashes = set(
        pd.util.hash_pandas_object(
            X_test, index=False
        )
    )

    feature_overlap = len(
        train_hashes.intersection(test_hashes)
    )

    print("\nFINAL PREPARATION SUMMARY")
    print("-" * 50)

    print("Random state:", RANDOM_STATE)
    print("Training shape:", X_train.shape)
    print("Testing shape:", X_test.shape)
    print("Number of features:", len(train_names))

    print("\nTraining class distribution:")
    print(y_train.value_counts().sort_index())

    print("\nTesting class distribution:")
    print(y_test.value_counts().sort_index())

    print("\nTraining sensor/class distribution:")
    print(pd.crosstab(
        train_metadata["sensor_type"],
        y_train
    ))

    print("\nTesting sensor/class distribution:")
    print(pd.crosstab(
        test_metadata["sensor_type"],
        y_test
    ))

    print("\nSimulation run overlap:", len(run_overlap))
    print("Sequence overlap:", len(sequence_overlap))

    print(
        "Identical feature-vector groups:",
        feature_overlap
    )

    if feature_overlap > 0:
        print(
            "WARNING: Review identical feature vectors "
            "before final evaluation."
        )

    print("\nDATA PREPARATION COMPLETED")
    print("No model training was performed.")

    return {
        "X_train": X_train,
        "X_test": X_test,
        "y_train": y_train,
        "y_test": y_test,
        "train_metadata": train_metadata,
        "test_metadata": test_metadata,
        "feature_names": train_names,
        "train_runs": train_runs,
        "test_runs": test_runs,
        "run_overlap": len(run_overlap),
        "sequence_overlap": len(sequence_overlap),
        "feature_overlap": feature_overlap
    }


if __name__ == "__main__":

    data_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else ROOT / "data" / "raw" / "sensor_dataset.csv"
    )

    if not data_path.is_file():
        raise FileNotFoundError(
            f"Dataset not found: {data_path}"
        )

    dataset = pd.read_csv(data_path)

    prepared_data = prepare_sensor_data(dataset)
