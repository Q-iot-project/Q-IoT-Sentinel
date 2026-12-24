import csv
import math
from collections import Counter
from generate_dataset import (
    OUTPUT_FILE, FIELDS, SENSORS,
    ANOMALY_TYPES, SAMPLING_INTERVAL
)

with open(OUTPUT_FILE, encoding="utf-8") as file:
    reader = csv.DictReader(file)
    assert reader.fieldnames == FIELDS
    records = list(reader)

assert len(records) == 30000

counts = Counter()
attack_counts = Counter()
last_timestamp = {}

sensors = {s["device_id"]: s for s in SENSORS}
simulation_run_ids = set()
sequence_metadata = {}

for row in records:
    device = row["device_id"]
    sensor = sensors[device]
    value = float(row["value"])
    timestamp = int(row["timestamp"])
    label = row["ground_truth_label"]
    run_id = row["simulation_run_id"]
    sequence_id = row["sequence_id"]

    assert run_id != ""
    simulation_run_ids.add(run_id)

    if label == "normal":
        assert sequence_id == ""
    else:
        assert sequence_id != ""

        metadata = (
            row["device_id"],
            row["attack_type"]
        )

        if sequence_id in sequence_metadata:
            assert sequence_metadata[sequence_id] == metadata
        else:
            sequence_metadata[sequence_id] = metadata

    assert math.isfinite(value)
    assert row["sensor_id"] == sensor["sensor_id"]
    assert row["sensor_type"] == sensor["sensor_type"]
    assert row["unit"] == sensor["unit"]
    assert label in ("normal", "attack")

    if device in last_timestamp:
        assert timestamp - last_timestamp[device] == SAMPLING_INTERVAL

    last_timestamp[device] = timestamp

    if label == "normal":
        assert sensor["min_value"] <= value <= sensor["max_value"]
        assert row["attack_type"] == ""
    else:
        assert row["attack_type"] in ANOMALY_TYPES
        attack_counts[(device, row["attack_type"])] += 1

    counts[(device, label)] += 1

for device in sensors:
    print("DEBUG COUNTS:", device, counts[(device, "normal")], counts[(device, "attack")])
    assert counts[(device, "normal")] == 5000
    assert counts[(device, "attack")] == 5000

    for attack in ANOMALY_TYPES:
        assert attack_counts[(device, attack)] > 0
assert len(simulation_run_ids) == 1
assert len(sequence_metadata) > 0

print("Simulation run ID validation: PASSED")
print("Sequence ID validation: PASSED")
print("Total records:", len(records))
print("Schema validation: PASSED")
print("Device validation: PASSED")
print("Timestamp validation: PASSED")
print("Label validation: PASSED")
print("Normal value validation: PASSED")
print("Anomaly coverage: PASSED")

print("\nAnomaly distribution:")

for key, count in sorted(attack_counts.items()):
    print(key, count)
print("\nTemporal anomaly distribution:")

for device_id in sorted(sensors):
    device_records = [
        row for row in records
        if row["device_id"] == device_id
    ]

    device_records.sort(
        key=lambda row: int(row["timestamp"])
    )

    total = len(device_records)
    bin_size = total // 10

    print(f"\n{device_id}:")

    for i in range(10):
        start = i * bin_size
        end = (i + 1) * bin_size if i < 9 else total

        time_bin = device_records[start:end]

        attacks = sum(
            row["ground_truth_label"] == "attack"
            for row in time_bin
        )

        attack_ratio = attacks / len(time_bin) * 100

        print(
            f"Period {i + 1}: "
            f"{attacks}/{len(time_bin)} attacks "
            f"({attack_ratio:.1f}%)"
        )
print("\nALL VALIDATION TESTS PASSED")