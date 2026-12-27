
# Q-IoT Sentinel — PQC Integration Guide

## 1. Status

Experimental integration module ready for local integration testing.

The existing v0.2 telemetry contract and HMAC-SHA256 mechanism remain unchanged.

The proposed PQC envelope is not yet an approved production protocol.

## 2. Cryptographic Algorithms

| Algorithm | Purpose |
|---|---|
| ML-KEM-768 | Shared secret establishment |
| HKDF-SHA256 | AES session key derivation |
| ML-DSA-65 | Digital signing and verification |
| AES-256-GCM | Authenticated encryption |

## 3. Dependencies

- Python 3.14.2 (local development environment)
- pqcrypto==1.0.0
- cryptography==50.0.2

Install from the repository root:

```bash
python -m pip install -r pqc/requirements.txt
```

## 4. Source Files

- `kem.py`: ML-KEM operations and key derivation.
- `signature.py`: ML-DSA signing and verification.
- `encryption.py`: AES-GCM encryption and decryption.
- `secure_telemetry.py`: Local research experiments.
- `integration.py`: Sender and receiver integration functions.
- `test_pqc.py`: Original cryptographic tests.
- `test_integration.py`: Integration and negative tests.
- `integration_example.py`: Local sender/receiver example.
- `benchmark.py`: Original performance benchmarking.
- `benchmark_results.json`: Local benchmark results.

## 5. Key Generation

Receiver setup:

```python
from pqc.integration import generate_receiver_keys

receiver_public, receiver_secret = generate_receiver_keys()
```

Sender setup:

```python
from pqc.integration import generate_sender_keys

sender_public, sender_secret = generate_sender_keys()
```

Both functions return tuples containing public and secret keys as bytes.

Secret keys must remain private.

Public keys must be distributed through a trusted mechanism and bound to the appropriate device or receiver identity.

The example generates temporary keys for local testing only.

## 6. Sender Integration — IoT Simulator

```python
from pqc.integration import protect_telemetry

protected = protect_telemetry(
    telemetry,
    receiver_public,
    sender_secret,
)
```

Inputs:

- telemetry: Original telemetry dictionary.
- receiver_public: Trusted receiver ML-KEM public key.
- sender_secret: Sender ML-DSA secret key.

Output:

- JSON-compatible protected message dictionary.

A fresh shared secret is established for each protected message.

The function does not publish messages to MQTT.

## 7. Receiver Integration — Backend

```python
from pqc.integration import recover_telemetry

telemetry = recover_telemetry(
    protected,
    receiver_secret,
    sender_public,
)
```

Inputs:

- protected: Received protected message dictionary.
- receiver_secret: Receiver ML-KEM secret key.
- sender_public: Trusted sender ML-DSA public key.

Output:

- Recovered telemetry dictionary after authenticated decryption and digital signature verification.

The receiver must additionally validate device identity, telemetry schema, authorization, and replay protection before accepting or storing the message.

## 8. Proposed Secure Message Envelope

```json
{
  "protocol_version": "pqc-integration-v1-preview",
  "algorithms": {
    "kem": "ML-KEM-768",
    "kdf": "HKDF-SHA256",
    "signature": "ML-DSA-65",
    "encryption": "AES-256-GCM"
  },
  "kem_ciphertext": "<base64>",
  "nonce": "<base64>",
  "encrypted_payload": "<base64>",
  "digital_signature": "<base64>"
}
```

Binary fields use Base64 encoding.

| Field | Raw Size |
|---|---|
| KEM ciphertext | 1088 bytes |
| AES-GCM nonce | 12 bytes |
| Digital signature | 3309 bytes |
| Encrypted payload | Plaintext size + 16 bytes |

The maximum serialized plaintext size is 16384 bytes.

Base64 encoding and JSON framing increase the transport size.

Protocol metadata and KEM ciphertext are bound to the authenticated encryption and signature context.

## 9. Telemetry Compatibility

The module accepts telemetry dictionaries and preserves their fields during protection and recovery.

Existing v0.2 sensor fields:

- device_id
- sensor_id
- sensor_type
- value
- unit
- timestamp

The existing HMAC signature field can be preserved if included in the original dictionary.

The module does not generate or validate HMAC signatures.

The proposed v0.3 message_id field is optional and can be preserved without modification.

Preserving message_id does not implement replay protection.

The protected envelope must not be published to the existing v0.2 ingestion path until the team approves the integration contract.

## 10. Error Handling

The integration module raises PQCIntegrationError when protection or recovery fails.

```python
from pqc.integration import (
    PQCIntegrationError,
    recover_telemetry,
)

try:
    telemetry = recover_telemetry(
        protected,
        receiver_secret,
        sender_public,
    )
except PQCIntegrationError:
    # Reject the message.
    # Record an appropriate security event.
    # Do not store unverified telemetry.
    raise
```

## 11. Testing

Run all cryptographic and integration tests:

```bash
python -m unittest pqc.test_pqc pqc.test_integration -v
```

Test suite:

- 20 original cryptographic tests.
- 20 integration tests.
- 40 total tests.

Run the local integration example:

```bash
python -m pqc.integration_example
```

The example simulates JSON transport locally.

It does not establish an MQTT connection or communicate with the backend.

## 12. Performance Evaluation

Existing benchmark results are available in:

`pqc/benchmark_results.json`

These results describe the original local cryptographic experiments.

They do not represent the complete network performance or the new JSON envelope transport overhead.

The integration module requires separate performance evaluation.

## 13. Remaining Integration Requirements

- Team approval of the secure message envelope.
- Trusted public key distribution.
- Secure private key storage.
- Device-to-key identity binding.
- Key rotation and revocation.
- MQTT topic and routing agreement.
- Replay protection and duplicate detection.
- Backend telemetry schema validation.
- Coordination with the existing HMAC mechanism.
- End-to-end MQTT and backend testing.
- Integration performance benchmarking.

## 14. Team Responsibilities

Mahmoud:
- PQC integration module.
- Cryptographic tests and documentation.
- Frontend visualization.

Laith:
- Simulator-side integration.
- Secure MQTT message publishing.

Qusai:
- Receiver-side integration.
- Backend validation and database persistence.

Khair:
- Security contract review.
- Authentication and replay protection coordination.

These responsibilities are proposed integration tasks
and require team coordination.

## 15. References

- NIST FIPS 203:
  https://csrc.nist.gov/pubs/fips/203/final

- NIST FIPS 204:
  https://csrc.nist.gov/pubs/fips/204/final

- NIST SP 800-38D:
  https://csrc.nist.gov/pubs/sp/800/38/d/final

- RFC 5869 — HKDF:
  https://www.rfc-editor.org/rfc/rfc5869

- Cryptography:
  https://cryptography.io/en/latest/hazmat/primitives/ciphers/aead/

- Python unittest:
  https://docs.python.org/3/library/unittest.html

## 16. Reproduce the signed telemetry envelope benchmark

From the project root, use Python 3.12 with the pinned PQC requirements.
The cross-module test additionally imports FastAPI, Pydantic and python-dotenv
from the backend environment. Use a clean virtual environment.

    python -m pip install -r pqc/requirements.txt -r backend/requirements.txt
    python -m unittest pqc.test_pqc pqc.test_integration pqc.test_envelope
    python -m pqc.benchmark_envelope

The last command replaces frontend/src/envelope_results.json with aggregate
measurements and environment metadata. Review changes before committing.
Each of three v0.2 fixtures uses the simulator HMAC function, a fresh
in-memory test key and a fixed synthetic timestamp. Never submit these
fixtures to a live ingestion endpoint. The cross-module test checks the
recovered model and backend HMAC validator with a temporary key lookup.
It does not exercise freshness checks, replay handling, MQTT or PostgreSQL.

Each sensor has 5 warmups and 100 measured in-process round trips.
Timing includes protection, compact JSON encoding and decoding, recovery
and verification. It excludes long-term key generation, initial HMAC creation,
transport and persistence. The table reports mean, median and nearest-rank
p95 in milliseconds. Overhead is compact JSON envelope bytes including
Base64 minus serialized signed telemetry bytes. It excludes network framing.
The preview leaves the team's MQTT schema unchanged. Live receiver and
key provisioning decisions require team review before deployment.
