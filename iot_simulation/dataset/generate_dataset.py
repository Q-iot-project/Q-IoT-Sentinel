import csv
import random
import uuid
from pathlib import Path

SEED = 42
NUM_RUNS = 5

NORMAL_RECORDS = 1000
ANOMALY_RECORDS = 1000
SAMPLING_INTERVAL = 1

START_TIMESTAMP = 1795737600
RUN_GAP_SECONDS = 3600

OUTPUT_FILE = Path(__file__).resolve().parent / "sensor_dataset.csv"

SENSORS = [
    {
        "device_id": "device01",
        "sensor_id": "temp_sensor_01",
        "sensor_type": "temperature",
        "unit": "C",
        "min_value": 20,
        "max_value": 35,
        "operating_min": 0,
        "operating_max": 60
    },
    {
        "device_id": "device02",
        "sensor_id": "pressure_sensor_01",
        "sensor_type": "pressure",
        "unit": "bar",
        "min_value": 2,
        "max_value": 6,
        "operating_min": 0,
        "operating_max": 10
    },
    {
        "device_id": "device03",
        "sensor_id": "flow_sensor_01",
        "sensor_type": "water-flow",
        "unit": "L/min",
        "min_value": 10,
        "max_value": 50,
        "operating_min": 0,
        "operating_max": 100
    }
]

FIELDS = [
    "device_id",
    "sensor_id",
    "sensor_type",
    "value",
    "unit",
    "timestamp",
    "ground_truth_label",
    "attack_type",
    "sequence_id",
    "simulation_run_id"

]
def generate_normal_value(sensor, previous_value, rng):
    minimum = sensor["min_value"]
    maximum = sensor["max_value"]

    midpoint = (minimum + maximum) / 2
    noise = rng.gauss(0, (maximum - minimum) * 0.02)

    value = previous_value + 0.05 * (
        midpoint - previous_value
    ) + noise

    value = max(minimum, min(maximum, value))

    return round(value, 2)
ANOMALY_TYPES = [
    "spike",
    "sudden_drop",
    "sensor_manipulation",
    "stuck_sensor",
    "gradual_drift",
    "excessive_noise"
]


def generate_anomaly_value(
    sensor, normal_value, previous_value,
    attack_type, step, rng
):
    span = sensor["max_value"] - sensor["min_value"]

    if attack_type == "spike":
        value = normal_value + span * rng.uniform(0.4, 0.8)

    elif attack_type == "sudden_drop":
     if sensor["sensor_type"] == "water-flow":
        value = -rng.uniform(5, 20)
     else:
        value = normal_value - span * rng.uniform(0.4, 0.8)

    elif attack_type == "sensor_manipulation":
        value = normal_value + span * 0.25

    elif attack_type == "stuck_sensor":
        value = previous_value

    elif attack_type == "gradual_drift":
                value = normal_value + span * min(0.01 * step, 0.4)

    elif attack_type == "excessive_noise":
        value = normal_value + rng.gauss(0, span * 0.25)

    else:
        raise ValueError("Unknown anomaly type")

    return round(value, 2)
def generate_sensor_records(
    sensor, start_timestamp, rng, simulation_run_id
):
    records = []

    normal_value = (
        sensor["min_value"] + sensor["max_value"]
    ) / 2

    previous_value = normal_value
    timestamp = start_timestamp

    normal_remaining = NORMAL_RECORDS
    anomaly_remaining = ANOMALY_RECORDS

    while normal_remaining > 0 or anomaly_remaining > 0:

        normal_progress = (
            (NORMAL_RECORDS - normal_remaining) / NORMAL_RECORDS
        )

        anomaly_progress = (
            (ANOMALY_RECORDS - anomaly_remaining) / ANOMALY_RECORDS
        )

        if normal_remaining > 0 and (
            anomaly_remaining == 0 or normal_progress <= anomaly_progress
        ):
            batch_size = min(rng.randint(20, 80), normal_remaining)

            for _ in range(batch_size):
                normal_value = generate_normal_value(
                    sensor, normal_value, rng
                )

                previous_value = normal_value

                records.append({
                    "device_id": sensor["device_id"],
                    "sensor_id": sensor["sensor_id"],
                    "sensor_type": sensor["sensor_type"],
                    "value": normal_value,
                    "unit": sensor["unit"],
                    "timestamp": timestamp,
                    "ground_truth_label": "normal",
                    "attack_type": "",
                    "sequence_id": "",
                    "simulation_run_id": simulation_run_id
                })

                timestamp += SAMPLING_INTERVAL

            normal_remaining -= batch_size

        else:
            attack_type = rng.choice(ANOMALY_TYPES)
            sequence_id = str(
    uuid.uuid5(
        uuid.NAMESPACE_DNS,
        f"{simulation_run_id}-{sensor['device_id']}-{timestamp}-{attack_type}"
    )
)
            if anomaly_remaining <= 80:
                batch_size = anomaly_remaining
            else:
                batch_size = rng.randint(
                   10,
                   min(80, anomaly_remaining - 10)
    )

            for step in range(batch_size):
                normal_value = generate_normal_value(
                    sensor, normal_value, rng
                )

                value = generate_anomaly_value(
                    sensor,
                    normal_value,
                    previous_value,
                    attack_type,
                    step,
                    rng
                )

                records.append({
                    "device_id": sensor["device_id"],
                    "sensor_id": sensor["sensor_id"],
                    "sensor_type": sensor["sensor_type"],
                    "value": value,
                    "unit": sensor["unit"],
                    "timestamp": timestamp,
                    "ground_truth_label": "attack",
                    "attack_type": attack_type,
                    "sequence_id": sequence_id,
                    "simulation_run_id": simulation_run_id
                    
                })

                previous_value = value
                timestamp += SAMPLING_INTERVAL

            anomaly_remaining -= batch_size

    return records
    return records
if __name__ == "__main__":
    all_records = []

    for run_index in range(NUM_RUNS):
        run_seed = SEED + run_index
        rng = random.Random(run_seed)

        simulation_run_id = str(
            uuid.uuid5(
                uuid.NAMESPACE_DNS,
                f"qiot-sentinel-{run_seed}"
            )
        )

        start_timestamp = START_TIMESTAMP + (
            run_index * (
                (NORMAL_RECORDS + ANOMALY_RECORDS)
                * SAMPLING_INTERVAL
                + RUN_GAP_SECONDS
            )
        )

        print(f"\nSimulation Run: {run_index + 1}")
        print("Seed:", run_seed)
        print("Run ID:", simulation_run_id)

        for sensor in SENSORS:
            records = generate_sensor_records(
                sensor,
                start_timestamp,
                rng,
                simulation_run_id
            )

            normal_count = sum(
                r["ground_truth_label"] == "normal"
                for r in records
            )

            attack_count = sum(
                r["ground_truth_label"] == "attack"
                for r in records
            )

            assert normal_count == NORMAL_RECORDS
            assert attack_count == ANOMALY_RECORDS

            all_records.extend(records)

            print("Sensor:", sensor["sensor_type"])
            print("Normal:", normal_count)
            print("Attack:", attack_count)

    assert len(all_records) == 30000

    all_records.sort(
        key=lambda r: (r["timestamp"], r["device_id"])
    )

    with open(
        OUTPUT_FILE, "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(all_records)

    print("\nTotal records:", len(all_records))
    print("Simulation runs:", NUM_RUNS)
    print("CSV file created successfully.")
    print("File location:", OUTPUT_FILE)