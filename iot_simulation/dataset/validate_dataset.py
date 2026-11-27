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

for row in records:
    device = row["device_id"]
    sensor = sensors[device]
    value = float(row["value"])
    timestamp = int(row["timestamp"])
    label = row["ground_truth_label"]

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
    assert counts[(device, "normal")] == 5000
    assert counts[(device, "attack")] == 5000

    for attack in ANOMALY_TYPES:
        assert attack_counts[(device, attack)] > 0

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

print("\nALL VALIDATION TESTS PASSED")