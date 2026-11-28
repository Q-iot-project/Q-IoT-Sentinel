
"""Local secure telemetry experiment for Q-IoT Sentinel."""

import json
import time
from uuid import uuid4
from hmac import compare_digest

from pqc import kem
from pqc import signature
from pqc import encryption


def create_sample_telemetry(include_message_id=False):
    """Create synthetic telemetry matching Laith's sensor fields."""

    telemetry = {
        "device_id": "device01",
        "sensor_id": "temp_sensor_01",
        "sensor_type": "temperature",
        "value": 25.6,
        "unit": "C",
        "timestamp": int(time.time()),
    }

    if include_message_id:
        telemetry["message_id"] = str(uuid4())

    return telemetry


def serialize_telemetry(telemetry):
    return json.dumps(
        telemetry,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def run_experiment(include_message_id=False):
    telemetry = create_sample_telemetry(
        include_message_id=include_message_id
    )

    plaintext = serialize_telemetry(telemetry)

    # Generate experimental receiver keys.
    kem_public, kem_secret = kem.generate_keypair()

    # Generate experimental sender signing keys.
    sign_public, sign_secret = signature.generate_keypair()

    # Establish a shared secret.
    kem_ciphertext, sender_secret = kem.encapsulate(
        kem_public
    )

    receiver_secret = kem.decapsulate(
        kem_secret,
        kem_ciphertext,
    )

    if not compare_digest(sender_secret, receiver_secret):
        raise RuntimeError("Shared secret mismatch")

    sender_key = kem.derive_session_key(sender_secret)
    receiver_key = kem.derive_session_key(receiver_secret)

    # Sign the synthetic telemetry.
    digital_signature = signature.sign_message(
        sign_secret,
        plaintext,
    )

    # Encrypt and authenticate the telemetry.
    associated_data = b"Q-IoT-Sentinel-PQC-Lab-v1"

    nonce, ciphertext = encryption.encrypt_data(
        sender_key,
        plaintext,
        associated_data,
    )

    # Recover and authenticate the telemetry.
    recovered = encryption.decrypt_data(
        receiver_key,
        nonce,
        ciphertext,
        associated_data,
    )

    # Verify the digital signature.
    verified = signature.verify_signature(
        sign_public,
        recovered,
        digital_signature,
    )

    if not verified:
        raise RuntimeError("Signature verification failed")

    if recovered != plaintext:
        raise RuntimeError("Telemetry recovery failed")

    recovered_telemetry = json.loads(
        recovered.decode("utf-8")
    )

    total_bytes = (
        len(kem_ciphertext)
        + len(nonce)
        + len(ciphertext)
        + len(digital_signature)
    )

    return {
        "status": "PASS",
        "mode": "local_research_experiment",
        "contract_reference": (
            "v0.3-preview"
            if include_message_id
            else "v0.2"
        ),
        "device_id": telemetry["device_id"],
        "message_id": telemetry.get("message_id"),
        "signature_verified": verified,
        "telemetry_recovered": (
            recovered_telemetry == telemetry
        ),
        "plaintext_bytes": len(plaintext),
        "kem_ciphertext_bytes": len(kem_ciphertext),
        "nonce_bytes": len(nonce),
        "encrypted_payload_bytes": len(ciphertext),
        "signature_bytes": len(digital_signature),
        "experimental_total_bytes": total_bytes,
        "experimental_overhead_bytes": (
            total_bytes - len(plaintext)
        ),
        "recovered_telemetry": recovered_telemetry,
    }


def main():
    print("=" * 60)
    print("Q-IoT Sentinel | Secure Telemetry Lab")
    print("=" * 60)

    print("\nExperiment 1: v0.2 sensor fields")

    result_v02 = run_experiment(
        include_message_id=False
    )

    print(json.dumps(result_v02, indent=4))

    print("\nExperiment 2: v0.3 Message ID preview")

    result_v03 = run_experiment(
        include_message_id=True
    )

    print(json.dumps(result_v03, indent=4))

    print("\nAll secure telemetry experiments passed.")


if __name__ == "__main__":
    main()
