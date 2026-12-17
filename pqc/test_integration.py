
"""Tests for the experimental PQC integration module."""

import base64
import copy
import json
import unittest

from pqc.integration import (
    ALGORITHMS,
    PROTOCOL_VERSION,
    MAX_TELEMETRY_BYTES,
    PQCIntegrationError,
    generate_receiver_keys,
    generate_sender_keys,
    protect_telemetry,
    recover_telemetry,
)

from pqc.secure_telemetry import create_sample_telemetry


class TestPQCIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        (
            cls.receiver_public,
            cls.receiver_secret,
        ) = generate_receiver_keys()

        (
            cls.sender_public,
            cls.sender_secret,
        ) = generate_sender_keys()

    def setUp(self):
        self.telemetry = create_sample_telemetry()

        self.protected = protect_telemetry(
            self.telemetry,
            self.receiver_public,
            self.sender_secret,
        )

    def recover(self, message):
        return recover_telemetry(
            message,
            self.receiver_secret,
            self.sender_public,
        )

    def tamper_binary_field(self, field):
        modified = copy.deepcopy(self.protected)

        raw = bytearray(
            base64.b64decode(modified[field])
        )

        raw[0] ^= 1

        modified[field] = base64.b64encode(
            raw
        ).decode("ascii")

        return modified

    def test_01_v02_round_trip(self):
        recovered = self.recover(self.protected)

        self.assertEqual(
            recovered,
            self.telemetry,
        )

    def test_02_v03_message_id_round_trip(self):
        telemetry = create_sample_telemetry(
            include_message_id=True
        )

        protected = protect_telemetry(
            telemetry,
            self.receiver_public,
            self.sender_secret,
        )

        recovered = self.recover(protected)

        self.assertEqual(recovered, telemetry)

        self.assertEqual(
            recovered["message_id"],
            telemetry["message_id"],
        )

    def test_03_json_transport_round_trip(self):
        serialized = json.dumps(self.protected)

        received = json.loads(serialized)

        self.assertEqual(
            self.recover(received),
            self.telemetry,
        )

    def test_04_protocol_version(self):
        self.assertEqual(
            self.protected["protocol_version"],
            PROTOCOL_VERSION,
        )

    def test_05_algorithm_metadata(self):
        self.assertEqual(
            self.protected["algorithms"],
            ALGORITHMS,
        )

    def test_06_plaintext_not_exposed(self):
        for field in self.telemetry:
            self.assertNotIn(
                field,
                self.protected,
            )

        serialized = json.dumps(self.protected)

        self.assertNotIn(
            self.telemetry["device_id"],
            serialized,
        )

        self.assertNotIn(
            self.telemetry["sensor_id"],
            serialized,
        )

    def test_07_fresh_message_protection(self):
        second = protect_telemetry(
            self.telemetry,
            self.receiver_public,
            self.sender_secret,
        )

        self.assertNotEqual(
            self.protected["kem_ciphertext"],
            second["kem_ciphertext"],
        )

        self.assertNotEqual(
            self.protected["nonce"],
            second["nonce"],
        )

        self.assertEqual(
            self.recover(second),
            self.telemetry,
        )

    def test_08_tampered_encrypted_payload(self):
        modified = self.tamper_binary_field(
            "encrypted_payload"
        )

        with self.assertRaises(PQCIntegrationError):
            self.recover(modified)

    def test_09_tampered_signature(self):
        modified = self.tamper_binary_field(
            "digital_signature"
        )

        with self.assertRaises(PQCIntegrationError):
            self.recover(modified)

    def test_10_tampered_nonce(self):
        modified = self.tamper_binary_field(
            "nonce"
        )

        with self.assertRaises(PQCIntegrationError):
            self.recover(modified)

    def test_11_tampered_kem_ciphertext(self):
        modified = self.tamper_binary_field(
            "kem_ciphertext"
        )

        with self.assertRaises(PQCIntegrationError):
            self.recover(modified)

    def test_12_wrong_receiver_key(self):
        _, wrong_secret = generate_receiver_keys()

        with self.assertRaises(PQCIntegrationError):
            recover_telemetry(
                self.protected,
                wrong_secret,
                self.sender_public,
            )

    def test_13_wrong_sender_key(self):
        wrong_public, _ = generate_sender_keys()

        with self.assertRaises(PQCIntegrationError):
            recover_telemetry(
                self.protected,
                self.receiver_secret,
                wrong_public,
            )

    def test_14_missing_required_field(self):
        modified = copy.deepcopy(self.protected)

        del modified["digital_signature"]

        with self.assertRaises(PQCIntegrationError):
            self.recover(modified)

    def test_15_unexpected_field(self):
        modified = copy.deepcopy(self.protected)

        modified["unexpected"] = "invalid"

        with self.assertRaises(PQCIntegrationError):
            self.recover(modified)

    def test_16_invalid_base64(self):
        modified = copy.deepcopy(self.protected)

        modified["nonce"] = "!!!invalid!!!"

        with self.assertRaises(PQCIntegrationError):
            self.recover(modified)

    def test_17_invalid_protocol_version(self):
        modified = copy.deepcopy(self.protected)

        modified["protocol_version"] = "unknown-v99"

        with self.assertRaises(PQCIntegrationError):
            self.recover(modified)

    def test_18_invalid_algorithm_metadata(self):
        modified = copy.deepcopy(self.protected)

        modified["algorithms"]["encryption"] = "unknown"

        with self.assertRaises(PQCIntegrationError):
            self.recover(modified)

    def test_19_invalid_telemetry_type(self):
        with self.assertRaises(PQCIntegrationError):
            protect_telemetry(
                "invalid telemetry",
                self.receiver_public,
                self.sender_secret,
            )

    def test_20_oversized_telemetry(self):
        telemetry = {
            "data": "x" * (MAX_TELEMETRY_BYTES + 1)
        }

        with self.assertRaises(PQCIntegrationError):
            protect_telemetry(
                telemetry,
                self.receiver_public,
                self.sender_secret,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
