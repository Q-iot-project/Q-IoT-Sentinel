import time
import json
import threading
import platform
from pathlib import Path

import numpy as np
import psutil
import sklearn
import qiskit
import qiskit_machine_learning

from sklearn.svm import SVC
from qiskit.circuit.library import zz_feature_map
from qiskit_machine_learning.kernels import (
    FidelityStatevectorKernel
)

from prepare_quantum_data import (
    X_train_q,
    X_test_q,
    y_train,
    y_test,
    SEED
)

REPEATS = 5

process = psutil.Process()
logical_cores = psutil.cpu_count(logical=True) or 1


# 1. Resource measurement function
def measure_resources(function):

    stop_event = threading.Event()

    baseline_memory = (
        process.memory_info().rss / (1024 ** 2)
    )

    memory_samples = [baseline_memory]

    def monitor_memory():
        while not stop_event.is_set():
            memory_samples.append(
                process.memory_info().rss / (1024 ** 2)
            )
            stop_event.wait(0.005)

    monitor = threading.Thread(
        target=monitor_memory,
        daemon=True
    )

    monitor.start()

    cpu_start = process.cpu_times()
    start = time.perf_counter()

    try:
        output = function()
    finally:
        elapsed = time.perf_counter() - start
        cpu_end = process.cpu_times()

        memory_samples.append(
            process.memory_info().rss / (1024 ** 2)
        )

        stop_event.set()
        monitor.join()

    cpu_seconds = (
        cpu_end.user + cpu_end.system
        - cpu_start.user - cpu_start.system
    )

    cpu_percent = (
        cpu_seconds / elapsed * 100
        if elapsed > 0 else 0
    )

    peak_memory = max(memory_samples)

    metrics = {
        "elapsed_seconds": elapsed,
        "cpu_time_seconds": cpu_seconds,
        "process_cpu_percent": cpu_percent,
        "normalized_cpu_percent": (
            cpu_percent / logical_cores
        ),
        "baseline_ram_mib": baseline_memory,
        "peak_sampled_ram_mib": peak_memory,
        "additional_ram_mib": (
            peak_memory - baseline_memory
        )
    }

    return output, metrics


# 2. Classical model
def train_classical():

    model = SVC(
        kernel="rbf",
        C=1.0,
        gamma="scale",
        class_weight="balanced",
        random_state=SEED
    )

    model.fit(X_train_q, y_train)

    return model


# 3. Quantum model
def train_quantum():

    feature_map = zz_feature_map(
        feature_dimension=X_train_q.shape[1],
        reps=2,
        entanglement="full"
    )

    kernel = FidelityStatevectorKernel(
        feature_map=feature_map,
        shots=None,
        enforce_psd=True
    )

    K_train = kernel.evaluate(X_train_q)

    model = SVC(
        kernel="precomputed",
        C=1.0,
        class_weight="balanced",
        random_state=SEED
    )

    model.fit(K_train, y_train)

    return model, kernel


def predict_quantum(model, kernel):

    K_test = kernel.evaluate(
        X_test_q,
        X_train_q
    )

    return model.predict(K_test)


# 4. Summarize repeated measurements
def summarize(records):

    summary = {}

    for key in records[0]:

        values = [record[key] for record in records]

        summary[key] = {
            "median": float(np.median(values)),
            "minimum": float(np.min(values)),
            "maximum": float(np.max(values))
        }

    return summary


# 5. Initialize results
results = {
    "environment": {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "processor": platform.processor(),
        "logical_cpu_cores": logical_cores,
        "physical_cpu_cores": psutil.cpu_count(
            logical=False
        ),
        "total_ram_mib": (
            psutil.virtual_memory().total / (1024 ** 2)
        ),
        "numpy": np.__version__,
        "scikit_learn": sklearn.__version__,
        "qiskit": qiskit.__version__,
        "qiskit_machine_learning": (
            qiskit_machine_learning.__version__
        ),
        "psutil": psutil.__version__
    },
    "experiment": {
        "repeats": REPEATS,
        "random_seed": SEED,
        "training_samples": len(y_train),
        "testing_samples": len(y_test),
        "features": X_train_q.shape[1]
    }
}

records = {
    "classical": {
        "training": [],
        "inference": []
    },
    "quantum": {
        "training": [],
        "inference": []
    }
}


# 6. Run repeated benchmarks
for i in range(REPEATS):

    print(f"\nBENCHMARK RUN {i + 1}/{REPEATS}")
    print("-" * 45)

    print("Measuring Classical SVM...")

    classical_model, train_metrics = (
        measure_resources(train_classical)
    )

    classical_pred, inference_metrics = (
        measure_resources(
            lambda: classical_model.predict(X_test_q)
        )
    )

    inference_metrics["samples_per_second"] = (
        len(y_test)
        / inference_metrics["elapsed_seconds"]
    )

    records["classical"]["training"].append(
        train_metrics
    )

    records["classical"]["inference"].append(
        inference_metrics
    )

    print("Measuring Quantum SVM...")

    quantum_output, train_metrics = (
        measure_resources(train_quantum)
    )

    quantum_model, quantum_kernel = quantum_output

    quantum_pred, inference_metrics = (
        measure_resources(
            lambda: predict_quantum(
                quantum_model,
                quantum_kernel
            )
        )
    )

    inference_metrics["samples_per_second"] = (
        len(y_test)
        / inference_metrics["elapsed_seconds"]
    )

    records["quantum"]["training"].append(
        train_metrics
    )

    records["quantum"]["inference"].append(
        inference_metrics
    )

    assert len(classical_pred) == len(y_test)
    assert len(quantum_pred) == len(y_test)

    print("Run completed.")

    del classical_model
    del quantum_model
    del quantum_kernel
    del quantum_output


# 7. Display median results
print("\nRESOURCE BENCHMARK RESULTS")
print("=" * 60)

for model_name in records:

    results[model_name] = {}

    for phase in ["training", "inference"]:

        summary = summarize(
            records[model_name][phase]
        )

        results[model_name][phase] = {
            "summary": summary,
            "individual_runs": (
                records[model_name][phase]
            )
        }

        print(
            f"\n{model_name.upper()} "
            f"- {phase.upper()}"
        )

        for key, value in summary.items():

            print(
                f"{key}: "
                f"{value['median']:.6f}"
            )


# 8. Document limitations
results["limitations"] = [
    "Five repeated timing measurements",
    "Preprocessing excluded from measurements",
    "Quantum kernel computation included",
    "Exact statevector simulation",
    "Process-wide CPU and RAM measurements",
    "RAM peaks sampled every 5 milliseconds",
    "Very short classical operations limit CPU precision",
    "Sequential benchmarks within the same process",
    "Fixed dataset split across all repetitions",
    "No demonstrated general quantum advantage"
]


# 9. Save results
output_path = (
    Path(__file__).resolve().parent
    / "resource_benchmark_results.json"
)

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=4)

print("\nResource benchmark completed.")
print("Results saved to:", output_path)
