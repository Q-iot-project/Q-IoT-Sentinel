
"""Security unit tests for Q-IoT Sentinel PQC Lab."""

import unittest
from uuid import UUID

from cryptography.exceptions import InvalidTag

from pqc import kem, signature, encryption
from pqc.secure_telemetry import (
    create_sample_telemetry,
    serialize_telemetry,
    run_experiment,
)


class TestMLKEM(unittest.TestCase):

    def test_key_sizes(self):
        pk, sk = kem.generate_keypair()

        self.assertEqual(len(pk), 1184)
        self.assertEqual(len(sk), 2400)

    def test_shared_secret(self):
        pk, sk = kem.generate_keypair()

        ct, sender_secret = kem.encapsulate(pk)
        receiver_secret = kem.decapsulate(sk, ct)

        self.assertEqual(sender_secret, receiver_secret)
        self.assertEqual(len(sender_secret), 32)
        self.assertEqual(len(ct), 1088)

    def test_session_key(self):
        pk, sk = kem.generate_keypair()

        ct, sender_secret = kem.encapsulate(pk)
        receiver_secret = kem.decapsulate(sk, ct)

        sender_key = kem.derive_session_key(sender_secret)
        receiver_key = kem.derive_session_key(receiver_secret)

        self.assertEqual(sender_key, receiver_key)
        self.assertEqual(len(sender_key), 32)


class TestMLDSA(unittest.TestCase):

    def setUp(self):
        self.pk, self.sk = signature.generate_keypair()
        self.message = b"Q-IoT Sentinel test telemetry"

    def test_key_sizes(self):
        self.assertEqual(len(self.pk), 1952)
        self.assertEqual(len(self.sk), 4032)

    def test_valid_signature(self):
        sig = signature.sign_message(
            self.sk, self.message
        )

        self.assertEqual(len(sig), 3309)

        self.assertTrue(
            signature.verify_signature(
                self.pk, self.message, sig
            )
        )

    def test_modified_message(self):
        sig = signature.sign_message(
            self.sk, self.message
        )

        self.assertFalse(
            signature.verify_signature(
                self.pk,
                self.message + b" modified",
                sig,
            )
        )

    def test_modified_signature(self):
        sig = bytearray(
            signature.sign_message(
                self.sk, self.message
            )
        )

        sig[0] ^= 1

        self.assertFalse(
            signature.verify_signature(
                self.pk,
                self.message,
                bytes(sig),
            )
        )

    def test_wrong_public_key(self):
        wrong_pk, _ = signature.generate_keypair()

        sig = signature.sign_message(
            self.sk, self.message
        )

        self.assertFalse(
            signature.verify_signature(
                wrong_pk, self.message, sig
            )
        )


class TestAESGCM(unittest.TestCase):

    def setUp(self):
        self.key = encryption.generate_key()
        self.message = b"Industrial telemetry"
        self.aad = b"device01"

        self.nonce, self.ct = encryption.encrypt_data(
            self.key,
            self.message,
            self.aad,
        )

    def test_encryption_decryption(self):
        recovered = encryption.decrypt_data(
            self.key,
            self.nonce,
            self.ct,
            self.aad,
        )

        self.assertEqual(recovered, self.message)

    def test_nonce_size(self):
        self.assertEqual(len(self.nonce), 12)

    def test_authentication_tag_size(self):
        self.assertEqual(
            len(self.ct),
            len(self.message) + 16,
        )

    def test_modified_ciphertext(self):
        modified = bytearray(self.ct)
        modified[0] ^= 1

        with self.assertRaises(InvalidTag):
            encryption.decrypt_data(
                self.key,
                self.nonce,
                bytes(modified),
                self.aad,
            )

    def test_wrong_key(self):
        wrong_key = encryption.generate_key()

        with self.assertRaises(InvalidTag):
            encryption.decrypt_data(
                wrong_key,
                self.nonce,
                self.ct,
                self.aad,
            )

    def test_modified_associated_data(self):
        with self.assertRaises(InvalidTag):
            encryption.decrypt_data(
                self.key,
                self.nonce,
                self.ct,
                b"device02",
            )


class TestSecureTelemetry(unittest.TestCase):

    def test_v02_sensor_fields(self):
        telemetry = create_sample_telemetry(False)

        expected_fields = {
            "device_id",
            "sensor_id",
            "sensor_type",
            "value",
            "unit",
            "timestamp",
        }

        self.assertEqual(
            set(telemetry.keys()),
            expected_fields,
        )

        self.assertEqual(
            telemetry["device_id"], "device01"
        )

        self.assertEqual(
            telemetry["sensor_id"], "temp_sensor_01"
        )

    def test_v03_message_id(self):
        telemetry = create_sample_telemetry(True)

        message_id = UUID(telemetry["message_id"])

        self.assertEqual(message_id.version, 4)

    def test_distinct_message_ids(self):
        first = create_sample_telemetry(True)
        second = create_sample_telemetry(True)

        self.assertNotEqual(
            first["message_id"],
            second["message_id"],
        )

    def test_message_id_signature_integrity(self):
        telemetry = create_sample_telemetry(True)

        pk, sk = signature.generate_keypair()

        original = serialize_telemetry(telemetry)

        sig = signature.sign_message(sk, original)

        modified = dict(telemetry)

        modified["message_id"] = (
            create_sample_telemetry(True)["message_id"]
        )

        self.assertFalse(
            signature.verify_signature(
                pk,
                serialize_telemetry(modified),
                sig,
            )
        )

    def test_v02_experiment(self):
        result = run_experiment(False)

        self.assertEqual(result["status"], "PASS")
        self.assertTrue(result["signature_verified"])
        self.assertTrue(result["telemetry_recovered"])
        self.assertIsNone(result["message_id"])

    def test_v03_experiment(self):
        result = run_experiment(True)

        self.assertEqual(result["status"], "PASS")
        self.assertTrue(result["signature_verified"])
        self.assertTrue(result["telemetry_recovered"])

        self.assertIsNotNone(result["message_id"])

        self.assertEqual(
            result["message_id"],
            result["recovered_telemetry"]["message_id"],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
