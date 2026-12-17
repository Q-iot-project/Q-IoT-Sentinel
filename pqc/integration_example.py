
"""Experimental sender/receiver integration example."""

import json

from pqc.integration import (
    generate_receiver_keys,
    generate_sender_keys,
    protect_telemetry,
    recover_telemetry,
)

from pqc.secure_telemetry import create_sample_telemetry


def main():
    print("=" * 60)
    print("Q-IoT Sentinel | PQC Integration Example")
    print("=" * 60)

    # Receiver setup (Qusai).
    receiver_public, receiver_secret = (
        generate_receiver_keys()
    )

    # Sender setup (Laith).
    sender_public, sender_secret = (
        generate_sender_keys()
    )

    # Synthetic telemetry for local testing.
    telemetry = create_sample_telemetry(
        include_message_id=True
    )

    print("\nOriginal telemetry:")
    print(json.dumps(telemetry, indent=4))

    # Sender-side protection.
    protected = protect_telemetry(
        telemetry,
        receiver_public,
        sender_secret,
    )

    # Simulate JSON transport.
    wire_message = json.dumps(
        protected,
        separators=(",", ":"),
    ).encode("utf-8")

    print("\nProtected message metadata:")
    print("Protocol:", protected["protocol_version"])
    print("Algorithms:", protected["algorithms"])
    print("Transport size:", len(wire_message), "bytes")

    # Simulated receiver-side processing.
    received_message = json.loads(
        wire_message.decode("utf-8")
    )

    recovered = recover_telemetry(
        received_message,
        receiver_secret,
        sender_public,
    )

    print("\nRecovered telemetry:")
    print(json.dumps(recovered, indent=4))

    if recovered != telemetry:
        raise RuntimeError("Telemetry recovery mismatch")

    print("\nEncryption: PASS")
    print("Decryption: PASS")
    print("Signature verification: PASS")
    print("JSON transport: PASS")
    print("Message ID preservation: PASS")

    print("\nPQC Integration Example: PASS")
    print("=" * 60)


if __name__ == "__main__":
    main()
