"""Local integration checks with the simulator and backend validators."""
import json
import secrets
import unittest
from unittest.mock import patch

from pqc.benchmark_envelope import SAMPLES, sample, measure
from pqc.integration import (
    generate_receiver_keys, generate_sender_keys, protect_telemetry, recover_telemetry,
)


class EnvelopeTests(unittest.TestCase):
    def test_three_signed_payloads(self):
        from backend.app.core import security
        from backend.app.models.telemetry import TelemetryInput
        from fastapi import HTTPException

        receiver, private = generate_receiver_keys()
        for fields in SAMPLES:
            with self.subTest(sensor=fields[2]):
                sender, signing = generate_sender_keys()
                key = secrets.token_hex(32)
                data = sample(fields, key)
                wire = json.dumps(protect_telemetry(data, receiver, signing))
                recovered = recover_telemetry(json.loads(wire), private, sender)
                validated = TelemetryInput.model_validate(recovered).model_dump()
                self.assertEqual(validated, data)
                with patch.object(security, "get_device_hmac_key", return_value=key):
                    security.verify_telemetry_signature(**validated)
                    validated["value"] += 1
                    with self.assertRaises(HTTPException) as error:
                        security.verify_telemetry_signature(**validated)
                    self.assertEqual(error.exception.status_code, 401)

    def test_public_metrics(self):
        report = measure(2, 1)
        self.assertEqual(len(report["benchmarks"]), 3)
        for row in report["benchmarks"]:
            self.assertEqual(row["iterations"], 2)
            self.assertEqual(row["overhead_bytes"], row["output_bytes"] - row["input_bytes"])
            self.assertGreater(row["overhead_bytes"], 0)
            self.assertGreaterEqual(row["p95_ms"], row["median_ms"])
            self.assertEqual(set(row), {"algorithm", "operation", "iterations", "input_bytes",
                                       "output_bytes", "overhead_bytes", "latency_ms",
                                       "median_ms", "p95_ms", "status"})

    def test_bad_counts(self):
        for args in [(0, 1), (2, -1)]:
            with self.assertRaises(ValueError):
                measure(*args)
