
"""Experimental PQC integration module for Q-IoT Sentinel.

This module provides sender-side protection and receiver-side
recovery of telemetry messages.

The envelope format is experimental and requires team approval
before integration with the existing MQTT telemetry contract.
"""

import base64
import binascii
import json

from pqc import kem
from pqc import signature
from pqc import encryption
from pqc.secure_telemetry import serialize_telemetry


PROTOCOL_VERSION = "pqc-integration-v1-preview"

ALGORITHMS = {
    "kem": "ML-KEM-768",
    "kdf": "HKDF-SHA256",
    "signature": "ML-DSA-65",
    "encryption": "AES-256-GCM",
}

MAX_TELEMETRY_BYTES = 16384

EXPECTED_FIELDS = {
    "protocol_version",
    "algorithms",
    "kem_ciphertext",
    "nonce",
    "encrypted_payload",
    "digital_signature",
}


class PQCIntegrationError(Exception):
    """Raised when telemetry protection or recovery fails."""


def encode_bytes(value):
    """Convert binary data to a JSON-compatible string."""
    return base64.b64encode(value).decode("ascii")


def decode_bytes(value, expected_length=None, max_length=None):
    """Decode and validate Base64 data."""

    if not isinstance(value, str):
        raise PQCIntegrationError("Invalid Base64 field type")

    limit = expected_length if expected_length is not None else max_length

    if limit is not None:
        encoded_limit = 4 * ((limit + 2) // 3)

        if len(value) > encoded_limit:
            raise PQCIntegrationError("Encoded field is too large")

    try:
        decoded = base64.b64decode(value, validate=True)

    except (ValueError, binascii.Error) as error:
        raise PQCIntegrationError("Invalid Base64 data") from error

    if expected_length is not None:
        if len(decoded) != expected_length:
            raise PQCIntegrationError("Invalid binary field length")

    if max_length is not None:
        if len(decoded) > max_length:
            raise PQCIntegrationError("Binary field is too large")

    return decoded


def generate_receiver_keys():
    """Generate ML-KEM receiver keys."""

    return kem.generate_keypair()


def generate_sender_keys():
    """Generate ML-DSA sender keys."""

    return signature.generate_keypair()


def build_associated_data(kem_ciphertext):
    """Bind protocol metadata and KEM ciphertext to AES-GCM."""

    metadata = {
        "protocol_version": PROTOCOL_VERSION,
        "algorithms": ALGORITHMS,
        "kem_ciphertext": encode_bytes(kem_ciphertext),
    }

    return serialize_telemetry(metadata)


def build_signature_input(plaintext, associated_data):
    """Bind the telemetry signature to the protocol context."""

    return (
        b"Q-IoT-Sentinel-PQC-Signature-v1\x00"
        + len(associated_data).to_bytes(4, "big")
        + associated_data
        + plaintext
    )


def protect_telemetry(
    telemetry,
    receiver_public_key,
    sender_secret_key,
):
    """Protect telemetry using the receiver and sender keys.

    Args:
        telemetry: Original telemetry dictionary.
        receiver_public_key: Trusted ML-KEM public key.
        sender_secret_key: Sender ML-DSA secret key.

    Returns:
        JSON-compatible protected telemetry dictionary.
    """

    if not isinstance(telemetry, dict):
        raise PQCIntegrationError(
            "Telemetry must be a dictionary"
        )

    try:
        plaintext = serialize_telemetry(telemetry)

        if len(plaintext) > MAX_TELEMETRY_BYTES:
            raise PQCIntegrationError(
                "Telemetry exceeds maximum size"
            )

        # Establish a fresh shared secret for this message.
        kem_ciphertext, shared_secret = kem.encapsulate(
            receiver_public_key
        )

        session_key = kem.derive_session_key(
            shared_secret
        )

        associated_data = build_associated_data(
            kem_ciphertext
        )

        # Sign telemetry and its protocol context.
        digital_signature = signature.sign_message(
            sender_secret_key,
            build_signature_input(
                plaintext,
                associated_data,
            ),
        )

        # Encrypt and authenticate the original telemetry.
        nonce, encrypted_payload = encryption.encrypt_data(
            session_key,
            plaintext,
            associated_data,
        )

        return {
            "protocol_version": PROTOCOL_VERSION,
            "algorithms": ALGORITHMS.copy(),
            "kem_ciphertext": encode_bytes(
                kem_ciphertext
            ),
            "nonce": encode_bytes(nonce),
            "encrypted_payload": encode_bytes(
                encrypted_payload
            ),
            "digital_signature": encode_bytes(
                digital_signature
            ),
        }

    except PQCIntegrationError:
        raise

    except Exception as error:
        raise PQCIntegrationError(
            "Telemetry protection failed"
        ) from error


def recover_telemetry(
    protected_message,
    receiver_secret_key,
    sender_public_key,
):
    """Decrypt and verify a protected telemetry message.

    Args:
        protected_message: Protected telemetry dictionary.
        receiver_secret_key: Receiver ML-KEM secret key.
        sender_public_key: Trusted sender ML-DSA public key.

    Returns:
        Original telemetry dictionary after verification.

    Raises:
        PQCIntegrationError: If recovery or verification fails.
    """

    if not isinstance(protected_message, dict):
        raise PQCIntegrationError(
            "Protected message must be a dictionary"
        )

    if set(protected_message) != EXPECTED_FIELDS:
        raise PQCIntegrationError(
            "Invalid protected message fields"
        )

    if protected_message.get(
        "protocol_version"
    ) != PROTOCOL_VERSION:
        raise PQCIntegrationError(
            "Unsupported protocol version"
        )

    if protected_message.get("algorithms") != ALGORITHMS:
        raise PQCIntegrationError(
            "Unsupported cryptographic algorithms"
        )

    try:
        kem_ciphertext = decode_bytes(
            protected_message["kem_ciphertext"],
            expected_length=1088,
        )

        nonce = decode_bytes(
            protected_message["nonce"],
            expected_length=12,
        )

        encrypted_payload = decode_bytes(
            protected_message["encrypted_payload"],
            max_length=MAX_TELEMETRY_BYTES + 16,
        )

        if len(encrypted_payload) < 16:
            raise PQCIntegrationError(
                "Invalid encrypted payload length"
            )

        digital_signature = decode_bytes(
            protected_message["digital_signature"],
            expected_length=3309,
        )

        # Recover the shared secret.
        shared_secret = kem.decapsulate(
            receiver_secret_key,
            kem_ciphertext,
        )

        session_key = kem.derive_session_key(
            shared_secret
        )

        associated_data = build_associated_data(
            kem_ciphertext
        )

        # Decrypt and authenticate the telemetry.
        plaintext = encryption.decrypt_data(
            session_key,
            nonce,
            encrypted_payload,
            associated_data,
        )

        # Verify the sender's digital signature.
        verified = signature.verify_signature(
            sender_public_key,
            build_signature_input(
                plaintext,
                associated_data,
            ),
            digital_signature,
        )

        if not verified:
            raise PQCIntegrationError(
                "Digital signature verification failed"
            )

        telemetry = json.loads(
            plaintext.decode("utf-8")
        )

        if not isinstance(telemetry, dict):
            raise PQCIntegrationError(
                "Recovered telemetry is not a dictionary"
            )

        if serialize_telemetry(telemetry) != plaintext:
            raise PQCIntegrationError(
                "Invalid telemetry serialization"
            )

        return telemetry

    except PQCIntegrationError:
        raise

    except Exception as error:
        raise PQCIntegrationError(
            "Telemetry recovery failed"
        ) from error
