
"""PQC performance benchmarks for Q-IoT Sentinel."""
import shutil
import json
import platform
import statistics

from pathlib import Path
from datetime import datetime, timezone
from time import perf_counter_ns
from importlib.metadata import version

from pqc import kem, signature, encryption

from pqc.secure_telemetry import (
    create_sample_telemetry,
    serialize_telemetry,
    run_experiment,
)

ITERATIONS = 100
WARMUP_ITERATIONS = 5

OUTPUT_FILE = (
    Path(__file__).resolve().parent
    / "benchmark_results.json"
)

def measure(
    algorithm,
    operation,
    function,
    input_bytes,
    output_bytes,
):
    """Measure execution time in milliseconds."""

    for _ in range(WARMUP_ITERATIONS):
        function()

    durations = []

    for _ in range(ITERATIONS):
        start = perf_counter_ns()

        function()

        end = perf_counter_ns()

        durations.append(
            (end - start) / 1_000_000
        )

    ordered = sorted(durations)

    average = statistics.mean(durations)

    p95_index = (
        (95 * len(ordered) + 99) // 100
    ) - 1

    return {
        "id": f"{algorithm}-{operation}",
        "algorithm": algorithm,
        "operation": operation,
        "iterations": ITERATIONS,
        "latency_ms": round(average, 6),
        "median_ms": round(
            statistics.median(durations), 6
        ),
        "min_ms": round(min(durations), 6),
        "max_ms": round(max(durations), 6),
        "p95_ms": round(
            ordered[p95_index], 6
        ),
        "std_dev_ms": round(
            statistics.pstdev(durations), 6
        ),
        "input_bytes": input_bytes,
        "output_bytes": output_bytes,
        "overhead_bytes": None,
    }

def benchmark_ml_kem():

    pk, sk = kem.generate_keypair()

    ct, shared_secret = kem.encapsulate(pk)

    recovered = kem.decapsulate(sk, ct)

    if recovered != shared_secret:
        raise RuntimeError("ML-KEM validation failed")

    return [
        measure(
            "ML-KEM-768",
            "Key Generation",
            kem.generate_keypair,
            0,
            len(pk) + len(sk),
        ),
        measure(
            "ML-KEM-768",
            "Encapsulation",
            lambda: kem.encapsulate(pk),
            len(pk),
            len(ct) + len(shared_secret),
        ),
        measure(
            "ML-KEM-768",
            "Decapsulation",
            lambda: kem.decapsulate(sk, ct),
            len(sk) + len(ct),
            len(shared_secret),
        ),
        measure(
            "HKDF-SHA256",
            "Session Key Derivation",
            lambda: kem.derive_session_key(
                shared_secret
            ),
            len(shared_secret),
            32,
        ),
    ]

def benchmark_ml_dsa(message):

    pk, sk = signature.generate_keypair()

    sig = signature.sign_message(sk, message)

    if not signature.verify_signature(
        pk, message, sig
    ):
        raise RuntimeError("ML-DSA validation failed")

    return [
        measure(
            "ML-DSA-65",
            "Key Generation",
            signature.generate_keypair,
            0,
            len(pk) + len(sk),
        ),
        measure(
            "ML-DSA-65",
            "Signing",
            lambda: signature.sign_message(
                sk, message
            ),
            len(sk) + len(message),
            len(sig),
        ),
        measure(
            "ML-DSA-65",
            "Verification",
            lambda: signature.verify_signature(
                pk, message, sig
            ),
            len(pk) + len(message) + len(sig),
            None,
        ),
    ]

def benchmark_aes_gcm(message):

    key = encryption.generate_key()

    aad = b"Q-IoT-Sentinel-PQC-Lab-v1"

    nonce, ciphertext = encryption.encrypt_data(
        key, message, aad
    )

    recovered = encryption.decrypt_data(
        key, nonce, ciphertext, aad
    )

    if recovered != message:
        raise RuntimeError("AES-GCM validation failed")

    encrypt_result = measure(
        "AES-256-GCM",
        "Encryption",
        lambda: encryption.encrypt_data(
            key, message, aad
        ),
        len(key) + len(message) + len(aad),
        len(nonce) + len(ciphertext),
    )

    encrypt_result["overhead_bytes"] = (
        len(nonce)
        + len(ciphertext)
        - len(message)
    )

    decrypt_result = measure(
        "AES-256-GCM",
        "Decryption",
        lambda: encryption.decrypt_data(
            key, nonce, ciphertext, aad
        ),
        len(key)
        + len(nonce)
        + len(ciphertext)
        + len(aad),
        len(message),
    )

    return [encrypt_result, decrypt_result]

def benchmark_secure_telemetry(include_message_id):

    result = run_experiment(
        include_message_id=include_message_id
    )

    contract = (
        "v0.3-preview"
        if include_message_id
        else "v0.2-fields"
    )

    benchmark = measure(
        "PQC Secure Telemetry",
        f"End-to-End {contract}",
        lambda: run_experiment(
            include_message_id=include_message_id
        ),
        result["plaintext_bytes"],
        result["experimental_total_bytes"],
    )

    benchmark["overhead_bytes"] = (
        result["experimental_overhead_bytes"]
    )

    benchmark["contract_reference"] = contract

    return benchmark

def main():

    print("=" * 65)
    print("Q-IoT Sentinel | PQC Performance Benchmark")
    print("=" * 65)

    print("Iterations:", ITERATIONS)
    print("Warmup iterations:", WARMUP_ITERATIONS)
    print("Python:", platform.python_version())

    telemetry = create_sample_telemetry(
        include_message_id=True
    )

    message = serialize_telemetry(telemetry)

    print("\nBenchmarking ML-KEM-768...")

    results = benchmark_ml_kem()

    print("Benchmarking ML-DSA-65...")

    results.extend(
        benchmark_ml_dsa(message)
    )

    print("Benchmarking AES-256-GCM...")

    results.extend(
        benchmark_aes_gcm(message)
    )

    print("Benchmarking secure telemetry v0.2 fields...")

    results.append(
        benchmark_secure_telemetry(False)
    )

    print("Benchmarking secure telemetry v0.3 preview...")

    results.append(
        benchmark_secure_telemetry(True)
    )

    report = {
        "project": "Q-IoT Sentinel",
        "mode": "local_research_benchmark",
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "iterations_per_operation": ITERATIONS,
        "warmup_iterations": WARMUP_ITERATIONS,
        "sample_payload_bytes": len(message),
        "environment": {
            "python": platform.python_version(),
            "system": platform.system(),
            "architecture": platform.machine(),
            "processor": platform.processor(),
            "pqcrypto": version("pqcrypto"),
            "cryptography": version("cryptography"),
        },
        "benchmarks": results,
        "limitations": [
            "Local synthetic telemetry only.",
            "No MQTT or network latency included.",
            "No database latency included.",
            "End-to-end includes fresh key generation.",
            "End-to-end includes serialization and validation.",
            "Message ID does not implement replay prevention.",
            "Byte counts exclude network framing.",
            "Primitive byte counts include key material.",
            "Key material itself is never exported.",
            "Not a production security protocol.",
        ],
    }

    OUTPUT_FILE.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    print("\n" + "=" * 65)
    print("BENCHMARK RESULTS")
    print("=" * 65)

    for result in results:

        print(
            f"\n{result['algorithm']} | "
            f"{result['operation']}"
        )

        print(
            f"Average: {result['latency_ms']:.6f} ms"
        )

        print(
            f"Median:  {result['median_ms']:.6f} ms"
        )

        print(
            f"P95:     {result['p95_ms']:.6f} ms"
        )

        print(
            f"Output:  {result['output_bytes']} bytes"
        )

    print("\n" + "=" * 65)

    print("Benchmark operations:", len(results))

    print("Measured executions:", len(results) * ITERATIONS)

    print("Results saved to:", OUTPUT_FILE)

    print("All benchmarks completed successfully.")

    print("=" * 65)

if __name__ == "__main__":
    main()

    frontend_directory = (
        Path(__file__).resolve().parent.parent
        / "frontend"
        / "src"
    )

    if frontend_directory.is_dir():
        frontend_output = (
            frontend_directory / "benchmark_results.json"
        )

        shutil.copy2(OUTPUT_FILE, frontend_output)

        print("\nFrontend benchmark results synchronized.")
        print(f"Frontend output: {frontend_output}")
    else:
        print("\nFrontend directory not found. Sync skipped.")