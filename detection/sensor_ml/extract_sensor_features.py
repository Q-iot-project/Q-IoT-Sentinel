
from pathlib import Path
import sys

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

WINDOWS = [5, 10, 20]

EXPECTED_INTERVAL = 1.0

SENSOR_TYPES = [
    "temperature",
    "pressure",
    "water-flow"
]

REQUIRED_COLUMNS = [
    "device_id",
    "sensor_id",
    "sensor_type",
    "timestamp",
    "value",
    "unit"
]


def extract_features(df):

    df = df.copy()

    # 1. Validate required columns
    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if df.empty:
        raise ValueError("Dataset is empty.")

    if df[REQUIRED_COLUMNS].isna().any().any():
        raise ValueError(
            "Missing values in required columns."
        )

    # 2. Validate sensor types
    unexpected_types = (
        set(df["sensor_type"].unique())
        - set(SENSOR_TYPES)
    )

    if unexpected_types:
        raise ValueError(
            f"Unexpected sensor types: {unexpected_types}"
        )

    # 3. Validate numerical readings
    df["value"] = pd.to_numeric(
        df["value"],
        errors="coerce"
    )

    if not np.isfinite(df["value"]).all():
        raise ValueError(
            "Invalid or non-finite sensor readings."
        )

    # 4. Convert timestamps
    numeric_timestamps = pd.to_numeric(
        df["timestamp"],
        errors="coerce"
    )

    if numeric_timestamps.notna().all():

        df["_timestamp_seconds"] = numeric_timestamps

    else:

        parsed = pd.to_datetime(
            df["timestamp"],
            errors="coerce",
            utc=True
        )

        df["_timestamp_seconds"] = (
            parsed - pd.Timestamp(
                "1970-01-01",
                tz="UTC"
            )
        ).dt.total_seconds()

    if not np.isfinite(
        df["_timestamp_seconds"]
    ).all():
        raise ValueError("Invalid timestamps.")

    # 5. Define independent sensor streams
    group_columns = [
        "device_id",
        "sensor_id",
        "sensor_type"
    ]

    if "simulation_run_id" in df.columns:

        if df["simulation_run_id"].isna().any():
            raise ValueError(
                "Missing simulation run identifiers."
            )

        group_columns.insert(
            0,
            "simulation_run_id"
        )

    # 6. Sort readings chronologically
    df = df.sort_values(
        group_columns + ["_timestamp_seconds"]
    ).reset_index(drop=True)

    if df.duplicated(
        group_columns + ["_timestamp_seconds"]
    ).any():
        raise ValueError(
            "Duplicate timestamps within sensor streams."
        )

    # 7. Validate consistent measurement units
    unit_counts = df.groupby(
        group_columns
    )["unit"].nunique()

    if (unit_counts > 1).any():
        raise ValueError(
            "Inconsistent units within sensor streams."
        )

    # 8. Separate streams at sampling gaps
    intervals = df.groupby(
        group_columns
    )["_timestamp_seconds"].diff()

    df["_new_segment"] = (
        intervals.isna()
        | ~np.isclose(
            intervals,
            EXPECTED_INTERVAL,
            rtol=0,
            atol=1e-6
        )
    )

    df["_segment_id"] = df.groupby(
        group_columns
    )["_new_segment"].cumsum()

    feature_groups = group_columns + [
        "_segment_id"
    ]

    grouped_values = df.groupby(
        feature_groups,
        sort=False
    )["value"]

    # 9. Basic numerical features
    df["current_value"] = df["value"]

    df["previous_value"] = (
        grouped_values.shift(1)
    )

    df["value_difference"] = (
        df["current_value"]
        - df["previous_value"]
    )

    df["absolute_difference"] = (
        df["value_difference"].abs()
    )

    feature_columns = [
        "current_value",
        "previous_value",
        "value_difference",
        "absolute_difference"
    ]

    # 10. Causal rolling window features
    for window in WINDOWS:

        rolling = grouped_values.rolling(
            window=window,
            min_periods=window
        )

        mean_col = f"rolling_mean_{window}"
        std_col = f"rolling_std_{window}"
        min_col = f"rolling_min_{window}"
        max_col = f"rolling_max_{window}"
        range_col = f"rolling_range_{window}"

        df[mean_col] = (
            rolling.mean()
            .reset_index(
                level=feature_groups,
                drop=True
            )
        )

        df[std_col] = (
            rolling.std(ddof=0)
            .reset_index(
                level=feature_groups,
                drop=True
            )
        )

        df[min_col] = (
            rolling.min()
            .reset_index(
                level=feature_groups,
                drop=True
            )
        )

        df[max_col] = (
            rolling.max()
            .reset_index(
                level=feature_groups,
                drop=True
            )
        )

        df[range_col] = (
            df[max_col] - df[min_col]
        )

        feature_columns.extend([
            mean_col,
            std_col,
            min_col,
            max_col,
            range_col
        ])

    # 11. Encode sensor types
    for sensor_type in SENSOR_TYPES:

        column_name = (
            "sensor_"
            + sensor_type.replace("-", "_")
        )

        df[column_name] = (
            df["sensor_type"] == sensor_type
        ).astype(int)

        feature_columns.append(column_name)

    # 12. Remove incomplete warm-up windows
    original_count = len(df)

    df = df.dropna(
        subset=feature_columns
    ).copy()

    removed_count = original_count - len(df)

    if df.empty:
        raise ValueError(
            "No complete feature windows available."
        )

    # 13. Validate final numerical features
    if not np.isfinite(
        df[feature_columns].to_numpy(dtype=float)
    ).all():
        raise ValueError(
            "Non-finite values in extracted features."
        )

    # 14. Prepare feature matrix
    X = df[feature_columns].copy()

    # Labels and attack metadata are not model inputs.
    y = None

    if "ground_truth_label" in df.columns:

        labels = df["ground_truth_label"]

        if (
            labels.isna().any()
            or not labels.isin(
                ["normal", "attack"]
            ).all()
        ):
            raise ValueError("Invalid class labels.")

        y = labels.map({
            "normal": 0,
            "attack": 1
        }).astype(int)

    # 15. Display extraction summary
    print("=" * 65)
    print("Q-IoT Sentinel - Sensor Feature Extraction")
    print("=" * 65)

    print("Original records:", original_count)
    print("Warm-up records removed:", removed_count)
    print("Remaining records:", len(df))
    print("Number of features:", len(feature_columns))
    print("Feature matrix shape:", X.shape)

    print("\nFeature names:")

    for index, feature in enumerate(
        feature_columns,
        start=1
    ):
        print(f"{index}. {feature}")

    print("\nMissing feature values:")
    print(X.isna().sum().sum())

    print("\nFirst five feature rows:")
    print(X.head())

    if y is not None:

        print("\nClass distribution:")
        print(y.value_counts())

    print("\nFEATURE EXTRACTION COMPLETED")
    print("No model training was performed.")

    return X, y, df, feature_columns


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

    X, y, metadata, feature_names = (
        extract_features(dataset)
    )
