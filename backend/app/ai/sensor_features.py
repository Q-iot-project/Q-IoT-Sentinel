
import numpy as np
import pandas as pd

WINDOWS = (5, 10, 20)

SENSOR_UNITS = {
    "temperature": "C",
    "pressure": "bar",
    "water-flow": "L/min",
}

FEATURE_NAMES = [
    "current_value",
    "previous_value",
    "value_difference",
    "absolute_difference",
]

for window in WINDOWS:
    FEATURE_NAMES.extend([
        f"rolling_mean_{window}",
        f"rolling_std_{window}",
        f"rolling_min_{window}",
        f"rolling_max_{window}",
        f"rolling_range_{window}",
    ])

FEATURE_NAMES.extend([
    "sensor_temperature",
    "sensor_pressure",
    "sensor_water_flow",
])


def extract_sensor_features(readings):
    if not isinstance(readings, (list, tuple)):
        raise ValueError("Readings must be a list or tuple.")

    if len(readings) != 20:
        raise ValueError("Exactly 20 readings are required.")

    df = pd.DataFrame(readings)

    required = [
        "device_id",
        "sensor_id",
        "sensor_type",
        "timestamp",
        "value",
        "unit",
    ]

    if not set(required).issubset(df.columns):
        raise ValueError("Missing required fields.")

    if df[required].isna().any().any():
        raise ValueError("Missing reading values.")

    group_fields = [
        "device_id", "sensor_id", "sensor_type", "unit"
    ]

    if "simulation_run_id" in df.columns:
        if df["simulation_run_id"].isna().any():
            raise ValueError("Missing simulation run ID.")
        group_fields.append("simulation_run_id")

    for field in group_fields:
        if df[field].nunique() != 1:
            raise ValueError(f"Inconsistent {field}.")

    sensor_type = df["sensor_type"].iloc[0]
    unit = df["unit"].iloc[0]

    if sensor_type not in SENSOR_UNITS:
        raise ValueError("Unsupported sensor type.")

    if unit != SENSOR_UNITS[sensor_type]:
        raise ValueError("Invalid measurement unit.")

    values = pd.to_numeric(
        df["value"], errors="coerce"
    ).to_numpy(dtype=float)

    if not np.isfinite(values).all():
        raise ValueError("Invalid sensor values.")

    timestamps = pd.to_numeric(
        df["timestamp"], errors="coerce"
    )

    if timestamps.notna().all():
        seconds = timestamps.to_numpy(dtype=float)
    else:
        parsed = pd.to_datetime(
            df["timestamp"], errors="coerce", utc=True
        )

        seconds = (
            parsed - pd.Timestamp("1970-01-01", tz="UTC")
        ).dt.total_seconds().to_numpy()

    if not np.isfinite(seconds).all():
        raise ValueError("Invalid timestamps.")

    if not np.isclose(
        np.diff(seconds), 1.0, rtol=0, atol=1e-6
    ).all():
        raise ValueError(
            "Readings must be chronological "
            "with one-second intervals."
        )

    difference = values[-1] - values[-2]

    features = {
        "current_value": values[-1],
        "previous_value": values[-2],
        "value_difference": difference,
        "absolute_difference": abs(difference),
    }

    for window in WINDOWS:
        series = pd.Series(values[-window:])
        rolling = series.rolling(window)

        minimum = rolling.min().iloc[-1]
        maximum = rolling.max().iloc[-1]

        features.update({
            f"rolling_mean_{window}":
                rolling.mean().iloc[-1],
            f"rolling_std_{window}":
                rolling.std(ddof=0).iloc[-1],
            f"rolling_min_{window}": minimum,
            f"rolling_max_{window}": maximum,
            f"rolling_range_{window}": maximum - minimum,
        })

    for name in SENSOR_UNITS:
        column = "sensor_" + name.replace("-", "_")
        features[column] = int(sensor_type == name)

    X = pd.DataFrame([features], columns=FEATURE_NAMES)

    if not np.isfinite(X.to_numpy(dtype=float)).all():
        raise ValueError("Invalid extracted features.")

    return X
