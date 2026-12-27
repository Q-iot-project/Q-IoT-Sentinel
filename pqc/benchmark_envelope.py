"""Measure the existing preview envelope locally. No network or credential files."""
import json
import platform
import secrets
import statistics
from datetime import datetime, timezone
from importlib.metadata import version
from math import ceil
from pathlib import Path
from time import perf_counter_ns

from iot_simulation.telemetry_security import generate_signature
from pqc.integration import (
    PROTOCOL_VERSION, generate_receiver_keys, generate_sender_keys,
    protect_telemetry, recover_telemetry,
)
from pqc.secure_telemetry import serialize_telemetry

SAMPLES = (
    ("device01", "temp_sensor_01", "temperature", 25.6, "C"),
    ("device02", "pressure_sensor_01", "pressure", 4.1, "bar"),
    ("device03", "flow_sensor_01", "water-flow", 32.4, "L/min"),
)


def sample(fields, key):
    device, sensor, kind, value, unit = fields
    data = dict(device_id=device, sensor_id=sensor, sensor_type=kind,
                value=value, unit=unit, timestamp=1795800000)
    data["signature"] = generate_signature(**data, key_hex=key)
    return data


def measure(iterations=100, warmup=5):
    if iterations < 1 or warmup < 0:
        raise ValueError("Invalid iteration count")
    receiver, private = generate_receiver_keys()
    rows = []
    for fields in SAMPLES:
        sender, signing = generate_sender_keys()
        data = sample(fields, secrets.token_hex(32))
        size = len(serialize_telemetry(data))
        timings = []
        for i in range(warmup + iterations):
            start = perf_counter_ns()
            envelope = protect_telemetry(data, receiver, signing)
            wire = json.dumps(envelope, separators=(",", ":")).encode()
            recovered = recover_telemetry(json.loads(wire), private, sender)
            elapsed = (perf_counter_ns() - start) / 1_000_000
            if recovered != data:
                raise RuntimeError("Round trip failed")
            if i >= warmup:
                timings.append(elapsed)
        rows.append(dict(
            algorithm="PQC JSON preview", operation=fields[2],
            iterations=iterations, input_bytes=size, output_bytes=len(wire),
            overhead_bytes=len(wire) - size,
            latency_ms=round(statistics.mean(timings), 6),
            median_ms=round(statistics.median(timings), 6),
            p95_ms=round(sorted(timings)[ceil(0.95 * iterations) - 1], 6),
            status="PASS",
        ))
    return dict(protocol=PROTOCOL_VERSION, warmup=warmup, benchmarks=rows,
                generated_at=datetime.now(timezone.utc).isoformat(),
                environment=dict(python=platform.python_version(), system=platform.system(),
                                 architecture=platform.machine(), pqcrypto=version("pqcrypto"),
                                 cryptography=version("cryptography")))


if __name__ == "__main__":
    report = measure()
    output = Path(__file__).resolve().parents[1] / "frontend/src/envelope_results.json"
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Verified all round trips. Aggregate metrics saved to", output.name)
