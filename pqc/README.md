# Q-IoT Sentinel — Post-Quantum Cryptography Module

## 1. Overview

The Post-Quantum Cryptography (PQC) module is a research component of Q-IoT Sentinel: Quantum-Enhanced Security and Post-Quantum Protection for Industrial Internet of Things.

The module evaluates standardized post-quantum cryptographic algorithms and authenticated encryption for protecting synthetic industrial IoT telemetry.

## 2. Objectives

- Evaluate post-quantum key establishment.
- Provide digital signature generation and verification.
- Protect telemetry confidentiality and integrity.
- Measure cryptographic execution time and data overhead.
- Evaluate the proposed message_id field.
- Visualize measured performance through the Quantum Lab dashboard.

## 3. Cryptographic Algorithms

| Algorithm | Purpose | Standard |
|---|---|---|
| ML-KEM-768 | Key encapsulation | NIST FIPS 203 |
| ML-DSA-65 | Digital signatures | NIST FIPS 204 |
| AES-256-GCM | Authenticated encryption | NIST SP 800-38D |
| HKDF-SHA256 | Session key derivation | RFC 5869 |

## 4. Project Structure

```text
pqc/
├── __init__.py
├── kem.py
├── signature.py
├── encryption.py
├── secure_telemetry.py
├── test_pqc.py
├── benchmark.py
├── benchmark_results.json
├── requirements.txt
└── README.md
```

## 5. Module Responsibilities

- `kem.py`: ML-KEM key generation, encapsulation, decapsulation, and session key derivation.
- `signature.py`: ML-DSA key generation, signing, and verification.
- `encryption.py`: AES-256-GCM authenticated encryption and decryption.
- `secure_telemetry.py`: Local secure telemetry experiments.
- `test_pqc.py`: Automated cryptographic functionality tests.
- `benchmark.py`: Performance measurement and frontend result synchronization.
- `benchmark_results.json`: Generated experimental performance results.

## 6. Installation

Run the following commands from the repository root using Windows PowerShell:

```powershell
py -m venv .venv-pqc

.\.venv-pqc\Scripts\python.exe -m pip install -r pqc/requirements.txt
```

### Dependencies

- Python 3.14.2 — tested environment
- pqcrypto 1.0.0
- cryptography 50.0.2

The local virtual environment must not be committed to version control.

## 7. Running the Experiments

```powershell
.\.venv-pqc\Scripts\python.exe -m pqc.secure_telemetry
```

The local experiment performs key establishment, session key derivation, digital signing, authenticated encryption, decryption, and signature verification.

The recovered telemetry is compared with the original telemetry to validate successful processing.

## 8. Automated Testing

```powershell
.\.venv-pqc\Scripts\python.exe -m unittest pqc.test_pqc -v
```

The test suite contains 20 tests covering:

- ML-KEM key establishment.
- Session key derivation.
- ML-DSA signature verification.
- Modified message and signature rejection.
- AES-GCM encryption and decryption.
- Authentication failure detection.
- Message ID generation and integrity.
- Secure telemetry processing.

## 9. Performance Benchmarking

```powershell
.\.venv-pqc\Scripts\python.exe -m pqc.benchmark
```

The benchmark evaluates 11 operations using:

- 100 measured iterations per operation.
- 5 warm-up iterations per operation.
- 1,100 measured executions in total.

Recorded metrics include:

- Average execution time.
- Median execution time.
- Minimum and maximum execution time.
- 95th percentile execution time (P95).
- Standard deviation.
- Input and output sizes.
- Applicable cryptographic overhead.

Execution times are reported in milliseconds and data sizes in bytes.

## 10. Frontend Integration

Benchmark results are generated in:

```text
pqc/benchmark_results.json
```

After successful benchmark execution, the results are automatically copied to:

```text
frontend/src/benchmark_results.json
```

The React Quantum Lab dashboard imports this snapshot and visualizes the measured results.

The dashboard displays local experimental results rather than live network measurements.

A new production frontend build is required after updating the benchmark snapshot.

## 11. Message ID Evaluation

Two experimental telemetry formats are evaluated:

- v0.2-fields: Base telemetry fields without message_id.
- v0.3-preview: Experimental telemetry containing a UUID version 4 message_id.

The comparison evaluates execution time, payload size, and cryptographic overhead.

The v0.3-preview is a research experiment and does not replace the approved team data contract.

Message ID generation alone does not provide replay protection. Replay prevention requires additional receiver-side validation and duplicate detection.

## 12. Research Limitations

- Experiments use local synthetic telemetry.
- MQTT communication latency is excluded.
- Network and database latency are excluded.
- End-to-end measurements include fresh key generation, serialization, and validation.
- Byte measurements exclude network framing.
- Primitive byte measurements may include key material sizes.
- Private keys and shared secrets are not exported in benchmark results.
- Benchmark results depend on hardware, software, and system load.
- The module is not a complete production security protocol.
- Backend and MQTT integration require further team coordination.

## 13. Current Status

Implemented:

- Post-quantum cryptographic primitives.
- Local secure telemetry experiments.
- Automated cryptographic tests.
- Performance benchmarking.
- Quantum Lab visualization.
- Automatic benchmark snapshot synchronization.
- Experimental message ID support.

Pending:

- Coordinated backend integration.
- MQTT integration.
- Approved v0.3 data contract adoption.
- Receiver-side replay prevention.
- Production security validation.
- Integrated system performance evaluation.

## 14. References

1. NIST FIPS 203 — Module-Lattice-Based Key-Encapsulation Mechanism Standard:
   https://csrc.nist.gov/pubs/fips/203/final

2. NIST FIPS 204 — Module-Lattice-Based Digital Signature Standard:
   https://csrc.nist.gov/pubs/fips/204/final

3. NIST SP 800-38D — Galois/Counter Mode:
   https://csrc.nist.gov/pubs/sp/800/38/d/final

4. RFC 5869 — HMAC-based Extract-and-Expand Key Derivation Function:
   https://www.rfc-editor.org/rfc/rfc5869

5. PQCrypto:
   https://pypi.org/project/pqcrypto/

6. Python Cryptography Documentation:
   https://cryptography.io/en/latest/

7. Python Performance Counter:
   https://docs.python.org/3/library/time.html#time.perf_counter_ns

8. Python Unit Testing:
   https://docs.python.org/3/library/unittest.html
   