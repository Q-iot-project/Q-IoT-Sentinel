import csv
import math
import uuid
from collections import Counter, defaultdict

from generate_dataset import (
    OUTPUT_FILE,
    FIELDS,
    SENSORS,
    ANOMALY_TYPES,
    SAMPLING_INTERVAL,
    NUM_RUNS,
    NORMAL_RECORDS,
    ANOMALY_RECORDS,
    SEED,
    START_TIMESTAMP,
    RUN_GAP_SECONDS
)

with open(OUTPUT_FILE, encoding="utf-8") as file:
    reader = csv.DictReader(file)
    assert reader.fieldnames == FIELDS
    records = list(reader)

assert len(records) == 30000

sensors = {s["device_id"]: s for s in SENSORS}

counts = Counter()
attack_counts = Counter()
run_counts = Counter()
simulation_run_ids = set()
sequence_metadata = {}
sequence_timestamps = defaultdict(list)
run_device_records = defaultdict(list)

expected_runs = {}

for i in range(NUM_RUNS):
    run_id = str(uuid.uuid5(
        uuid.NAMESPACE_DNS,
        f"qiot-sentinel-{SEED + i}"
    ))

    expected_runs[run_id] = START_TIMESTAMP + i * (
        (NORMAL_RECORDS + ANOMALY_RECORDS)
        * SAMPLING_INTERVAL + RUN_GAP_SECONDS
    )

for row in records:
    device = row["device_id"]
    sensor = sensors[device]
    value = float(row["value"])
    timestamp = int(row["timestamp"])
    label = row["ground_truth_label"]
    run_id = row["simulation_run_id"]
    sequence_id = row["sequence_id"]

    assert run_id in expected_runs
    simulation_run_ids.add(run_id)

    assert math.isfinite(value)
    assert row["sensor_id"] == sensor["sensor_id"]
    assert row["sensor_type"] == sensor["sensor_type"]
    assert row["unit"] == sensor["unit"]
    assert label in ("normal", "attack")

    if label == "normal":
        assert sequence_id == ""
        assert row["attack_type"] == ""
        assert sensor["min_value"] <= value <= sensor["max_value"]

    else:
        assert sequence_id != ""
        assert row["attack_type"] in ANOMALY_TYPES

        metadata = (
            run_id,
            device,
            row["attack_type"]
        )

        if sequence_id in sequence_metadata:
            assert sequence_metadata[sequence_id] == metadata
        else:
            sequence_metadata[sequence_id] = metadata

        sequence_timestamps[sequence_id].append(timestamp)

        attack_counts[
            (device, row["attack_type"])
        ] += 1

        if (
            sensor["sensor_type"] == "water-flow"
            and row["attack_type"] == "sudden_drop"
        ):
            assert value < 0

    counts[(device, label)] += 1
    run_counts[(run_id, device, label)] += 1
    run_device_records[(run_id, device)].append(row)

assert simulation_run_ids == set(expected_runs)
assert len(simulation_run_ids) == NUM_RUNS
assert len(sequence_metadata) > 0

for device in sensors:
    assert counts[(device, "normal")] == NUM_RUNS * NORMAL_RECORDS
    assert counts[(device, "attack")] == NUM_RUNS * ANOMALY_RECORDS

    for attack in ANOMALY_TYPES:
        assert attack_counts[(device, attack)] > 0

for run_id in sorted(simulation_run_ids):
    print("\nSimulation Run:", run_id)

    for device in sensors:
        normal = run_counts[(run_id, device, "normal")]
        attack = run_counts[(run_id, device, "attack")]

        assert normal == NORMAL_RECORDS
        assert attack == ANOMALY_RECORDS

        device_records = sorted(
            run_device_records[(run_id, device)],
            key=lambda row: int(row["timestamp"])
        )

        timestamps = [
            int(row["timestamp"])
            for row in device_records
        ]

        assert timestamps[0] == expected_runs[run_id]

        assert all(
            b - a == SAMPLING_INTERVAL
            for a, b in zip(timestamps, timestamps[1:])
        )

        print(device, "Normal:", normal, "Attack:", attack)

        print("Temporal distribution:")

        bin_size = len(device_records) // 10

        for i in range(10):
            period = device_records[
                i * bin_size:(i + 1) * bin_size
            ]

            attacks = sum(
                row["ground_truth_label"] == "attack"
                for row in period
            )

            assert 0 < attacks < len(period), (
                f"Temporal period lacks one class: {run_id}/{device}/{i + 1}"
            )
            ratio = attacks / len(period) * 100

            print(f"Period {i + 1}: {ratio:.1f}% attacks")

print("\nPer-run anomaly coverage:")

missing_coverage = []

for (run_id, device), device_records in sorted(
    run_device_records.items()
):
    present_attacks = {
        row["attack_type"]
        for row in device_records
        if row["ground_truth_label"] == "attack"
    }

    missing_attacks = set(ANOMALY_TYPES) - present_attacks

    print(
        run_id,
        device,
        f"{len(present_attacks)}/{len(ANOMALY_TYPES)}",
        "anomaly types"
    )

    if missing_attacks:
        missing_coverage.append(
            (run_id, device, sorted(missing_attacks))
        )

print("\nMissing coverage:", len(missing_coverage))

for item in missing_coverage:
    print(item)

assert not missing_coverage, (
    f"Missing anomaly coverage for {len(missing_coverage)} run/device combinations"
)

short_sequences = 0

for sequence_id, timestamps in sequence_timestamps.items():
    timestamps.sort()

    assert all(
        b - a == SAMPLING_INTERVAL
        for a, b in zip(timestamps, timestamps[1:])
    )

    assert 10 <= len(timestamps) <= 80

    if len(timestamps) < 10:
        short_sequences += 1

print("\nTotal records:", len(records))
print("Simulation runs:", len(simulation_run_ids))
print("Anomaly sequences:", len(sequence_metadata))
print("Short sequences:", short_sequences)

print("\nAnomaly distribution:")

for key, count in sorted(attack_counts.items()):
    print(key, count)

print("\nSchema validation: PASSED")
print("Device validation: PASSED")
print("Timestamp validation: PASSED")
print("Run ID validation: PASSED")
print("Run class balance: PASSED")
print("Sequence integrity: PASSED")
print("Normal value validation: PASSED")
print("Anomaly coverage: PASSED")

print("\nALL VALIDATION TESTS PASSED")