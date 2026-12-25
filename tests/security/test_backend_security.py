"""Independent security regression tests against the existing v0.2 backend."""
import asyncio
import hashlib
import hmac
import os
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from pydantic import ValidationError

from backend.app.core import security
from backend.app.models.telemetry import TelemetryInput


KEY = bytes(range(32))  # public synthetic test vector, never a runtime key
SAMPLE = dict(device_id="device01", sensor_id="temp_sensor_01",
              sensor_type="temperature", value=25.0, unit="C",
              timestamp=1800000000)


def signed():
    # A literal known canonical message, independent of backend formatting.
    msg = b"device01|temp_sensor_01|temperature|25.000000|C|1800000000"
    return hmac.new(KEY, msg, hashlib.sha256).hexdigest()


class TestBackendSecurity(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "DEVICE01_API_TOKEN": "synthetic-device-one",
            "DEVICE02_API_TOKEN": "synthetic-device-two",
            "DEVICE03_API_TOKEN": "synthetic-device-three",
            "DEVICE01_HMAC_KEY": KEY.hex(),
            "BACKEND_API_TOKEN": "synthetic-backend",
        }, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)

    def assert_status(self, code, fn, *args, **kwargs):
        with self.assertRaises(HTTPException) as caught:
            fn(*args, **kwargs)
        self.assertEqual(caught.exception.status_code, code)

    def test_registered_devices(self):
        for device, token in zip(("device01", "device02", "device03"),
                                 ("one", "two", "three")):
            with self.subTest(device=device):
                security.verify_device_token(device, "synthetic-device-" + token)

    def test_missing_device_token(self):
        self.assert_status(401, security.verify_device_token, "device01", None)

    def test_wrong_device_token(self):
        self.assert_status(401, security.verify_device_token, "device01", "invalid")

    def test_cross_device_token(self):
        self.assert_status(401, security.verify_device_token, "device02", "synthetic-device-one")

    def test_unknown_device(self):
        self.assert_status(401, security.verify_device_token, "device99", "synthetic-device-one")

    def test_unconfigured_device_token(self):
        del os.environ["DEVICE01_API_TOKEN"]
        self.assert_status(401, security.verify_device_token, "device01", "synthetic-device-one")

    def test_valid_hmac(self):
        security.verify_telemetry_signature(**SAMPLE, signature=signed())

    def test_tampered_value(self):
        self.assert_status(401, security.verify_telemetry_signature,
                           **{**SAMPLE, "value": 99.0}, signature=signed())

    def test_tampered_timestamp(self):
        self.assert_status(401, security.verify_telemetry_signature,
                           **{**SAMPLE, "timestamp": 1800000001}, signature=signed())

    def test_tampered_sensor(self):
        self.assert_status(401, security.verify_telemetry_signature,
                           **{**SAMPLE, "sensor_id": "other"}, signature=signed())

    def test_invalid_signature(self):
        self.assert_status(401, security.verify_telemetry_signature,
                           **SAMPLE, signature="0" * 64)

    def test_missing_key(self):
        del os.environ["DEVICE01_HMAC_KEY"]
        self.assert_status(401, security.verify_telemetry_signature,
                           **SAMPLE, signature=signed())

    def test_invalid_key_configuration(self):
        for key in ("bad-hex", "abcd", "00 " * 32):
            with self.subTest(key_type="invalid"):
                os.environ["DEVICE01_HMAC_KEY"] = key
                self.assert_status(500, security.verify_telemetry_signature,
                                   **SAMPLE, signature=signed())

    def test_valid_backend_token(self):
        self.assertTrue(asyncio.run(security.verify_backend_token("synthetic-backend")))

    def test_invalid_backend_token(self):
        for token in (None, "", "invalid", "synthetic-device-one"):
            with self.subTest(token_type="invalid"):
                self.assert_status(401, lambda: asyncio.run(security.verify_backend_token(token)))

    def test_unconfigured_backend_token(self):
        del os.environ["BACKEND_API_TOKEN"]
        self.assert_status(401, lambda: asyncio.run(security.verify_backend_token("synthetic-backend")))

    def test_valid_schema(self):
        self.assertEqual(TelemetryInput(**SAMPLE, signature=signed()).value, 25.0)

    def test_invalid_schema(self):
        for change in (
            {"device_id": "invalid"}, {"sensor_type": "unknown"},
            {"unit": "unknown"}, {"sensor_id": ""}, {"value": "not-a-number"},
            {"value": float("nan")}, {"timestamp": 0},
            {"signature": "invalid"}, {"extra": 1},
        ):
            with self.subTest(field=next(iter(change))):
                with self.assertRaises(ValidationError):
                    TelemetryInput(**{**SAMPLE, "signature": signed(), **change})


if __name__ == "__main__":
    unittest.main()
