
from pathlib import Path
import pandas as pd
import numpy as np
import sys


# Dataset location
ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    Path(sys.argv[1])
    if len(sys.argv) > 1
    else ROOT / "data" / "raw" / "sensor_dataset.csv"
)


def inspect_dataset():

    print("=" * 65)
    print("Q-IoT Sentinel - Sensor Dataset Inspection")
    print("=" * 65)

    # 1. Check dataset availability
    if not DATA_PATH.is_file():
        print(f"ERROR: Dataset not found: {DATA_PATH}")
        return

    df = pd.read_csv(DATA_PATH)

    # 2. Dataset overview
    print("\n1. DATASET OVERVIEW")
    print("-" * 50)

    print("Dataset path:", DATA_PATH)
    print("Dataset shape:", df.shape)
    print("Total records:", len(df))
    print("Total columns:", len(df.columns))

    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nData types:")
    print(df.dtypes)

    print("\nFirst five records:")
    print(df.head())

    # 3. Required columns
    print("\n2. REQUIRED COLUMNS")
    print("-" * 50)

    required_columns = [
        "device_id",
        "sensor_id",
        "sensor_type",
        "timestamp",
        "value",
        "unit",
        "ground_truth_label",
        "attack_type"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        print("Missing columns:", missing_columns)
        return

    print("All required columns are available.")

    # 4. Data quality
    print("\n3. DATA QUALITY")
    print("-" * 50)

    print("Duplicate rows:", df.duplicated().sum())

    print("\nMissing values:")
    print(df.isnull().sum())

    values = pd.to_numeric(df["value"], errors="coerce")

    print(
        "\nInvalid or non-finite sensor values:",
        (~np.isfinite(values)).sum()
    )

    df["value"] = values

    # 5. Sensor distribution
    print("\n4. SENSOR DISTRIBUTION")
    print("-" * 50)

    print(df["sensor_type"].value_counts())

    print("\nNumber of devices:", df["device_id"].nunique())
    print("Number of sensors:", df["sensor_id"].nunique())

    # 6. Class distribution
    print("\n5. CLASS DISTRIBUTION")
    print("-" * 50)

    print(df["ground_truth_label"].value_counts())

    print("\nClass percentages:")
    print(
        df["ground_truth_label"]
        .value_counts(normalize=True)
        .mul(100)
        .round(2)
    )

    print("\nClass distribution per sensor:")

    print(
        pd.crosstab(
            df["sensor_type"],
            df["ground_truth_label"]
        )
    )

    valid_labels = {"normal", "attack"}

    unexpected_labels = set(
        df["ground_truth_label"].dropna().unique()
    ) - valid_labels

    print("\nUnexpected labels:", unexpected_labels)

    # 7. Anomaly distribution
    print("\n6. ANOMALY DISTRIBUTION")
    print("-" * 50)

    attack_df = df[
        df["ground_truth_label"] == "attack"
    ]

    print(attack_df["attack_type"].value_counts(dropna=False))

    print("\nAnomaly distribution per sensor:")

    print(
        pd.crosstab(
            attack_df["sensor_type"],
            attack_df["attack_type"]
        )
    )

    print(
        "\nAttack records with missing attack type:",
        attack_df["attack_type"].isna().sum()
    )

    # 8. Sensor value statistics
    print("\n7. SENSOR VALUE STATISTICS")
    print("-" * 50)

    print(
        df.groupby(
            ["sensor_type", "unit", "ground_truth_label"]
        )["value"].agg(
            ["count", "min", "max", "mean", "std"]
        ).round(4)
    )

    print("\nNegative readings per sensor:")

    print(
        df[df["value"] < 0]
        .groupby("sensor_type")
        .size()
    )

    # 9. Sequence metadata
    print("\n8. SEQUENCE METADATA")
    print("-" * 50)

    metadata_columns = [
        "sequence_id",
        "simulation_run_id"
    ]

    for col in metadata_columns:

        if col in df.columns:
            print(f"{col}: AVAILABLE")
            print("Unique values:", df[col].nunique())
            print("Missing values:", df[col].isna().sum())

        else:
            print(f"{col}: MISSING")

    # 10. Temporal analysis
    print("\n9. TEMPORAL ANALYSIS")
    print("-" * 50)

    numeric_timestamps = pd.to_numeric(
        df["timestamp"],
        errors="coerce"
    )

    if numeric_timestamps.notna().all():

        # Current dataset uses Unix timestamps in seconds.
        df["_timestamp_seconds"] = numeric_timestamps

    else:

        parsed_timestamps = pd.to_datetime(
            df["timestamp"],
            errors="coerce",
            utc=True
        )

        df["_timestamp_seconds"] = (
            parsed_timestamps - pd.Timestamp(
                "1970-01-01", tz="UTC"
            )
        ).dt.total_seconds()

    print(
        "Invalid timestamps:",
        (~np.isfinite(df["_timestamp_seconds"])).sum()
    )

    temporal_df = df[
        np.isfinite(df["_timestamp_seconds"])
    ].copy()

    group_columns = [
        "device_id",
        "sensor_id",
        "sensor_type"
    ]

    if "simulation_run_id" in df.columns:
        group_columns.insert(0, "simulation_run_id")

    for group, sensor_df in temporal_df.groupby(
        group_columns, dropna=False
    ):

        print(f"\nSensor group: {group}")

        sensor_df = sensor_df.sort_values(
            "_timestamp_seconds"
        ).copy()

        intervals = (
            sensor_df["_timestamp_seconds"]
            .diff()
            .dropna()
        )

        print("Total readings:", len(sensor_df))
        print("Median sampling interval:", intervals.median())
        print("Minimum interval:", intervals.min())
        print("Maximum interval:", intervals.max())
        print("Duplicate timestamps:", (intervals == 0).sum())

        # Divide each sensor stream into ten temporal blocks.
        blocks = np.array_split(
            np.arange(len(sensor_df)),
            10
        )

        print("\nTemporal class distribution:")

        for block_number, positions in enumerate(
            blocks, start=1
        ):

            block = sensor_df.iloc[positions]

            normal = (
                block["ground_truth_label"] == "normal"
            ).sum()

            attack = (
                block["ground_truth_label"] == "attack"
            ).sum()

            print(
                f"Block {block_number}: "
                f"Normal={normal}, Attack={attack}"
            )

        # Diagnostic chronological split.
        # This is not the final training/test split.
        split_index = int(len(sensor_df) * 0.8)

        train_part = sensor_df.iloc[:split_index]
        test_part = sensor_df.iloc[split_index:]

        print("\nChronological 80/20 diagnostic:")

        print("Training distribution:")
        print(train_part["ground_truth_label"].value_counts())

        print("Testing distribution:")
        print(test_part["ground_truth_label"].value_counts())

        if test_part["ground_truth_label"].nunique() < 2:
            print(
                "WARNING: Chronological test partition "
                "does not contain both classes."
            )

    # 11. Final status
    print("\n" + "=" * 65)
    print("DATASET INSPECTION COMPLETED")
    print("=" * 65)

    print("No model training was performed.")
    print("Dataset suitability requires further review.")


if __name__ == "__main__":
    inspect_dataset()
