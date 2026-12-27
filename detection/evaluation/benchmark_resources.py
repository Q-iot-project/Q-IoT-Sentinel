
import sys
import time
import json
import threading
import platform
import joblib
import psutil

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "detection" / "classical_ml"

sys.path.insert(0, str(MODEL_DIR))

from prepare_data import X_test, y_test

preprocessor = joblib.load(
    MODEL_DIR / "preprocessor.pkl"
)

X_eval = preprocessor.transform(X_test)

models = {
    "Random Forest": "random_forest_model.pkl",
    "Linear SVM": "svm_model.pkl"
}

process = psutil.Process()
cpu_count = psutil.cpu_count(logical=True) or 1

results = {
    "environment": {
        "platform": platform.platform(),
        "processor": platform.processor(),
        "logical_cpu_cores": cpu_count,
        "physical_cpu_cores": psutil.cpu_count(logical=False),
        "total_ram_mb": psutil.virtual_memory().total / (1024 ** 2),
        "psutil_version": psutil.__version__
    },
    "test_samples": len(y_test),
    "features": X_eval.shape[1],
    "models": {}
}

def cpu_seconds():
    times = process.cpu_times()
    return times.user + times.system

def benchmark(filename):

    model = joblib.load(MODEL_DIR / filename)

    # Warm-up
    model.predict(X_eval[:100])

    baseline = process.memory_info().rss
    memory_samples = [baseline]
    stop_event = threading.Event()

    def monitor_memory():
        while not stop_event.is_set():
            memory_samples.append(
                process.memory_info().rss
            )
            stop_event.wait(0.01)

    monitor = threading.Thread(
        target=monitor_memory,
        daemon=True
    )

    monitor.start()

    batches = 0
    cpu_start = cpu_seconds()
    start = time.perf_counter()

    try:
        # Benchmark for at least 5 seconds
        while time.perf_counter() - start < 5:
            model.predict(X_eval)
            batches += 1

        elapsed = time.perf_counter() - start
        cpu_used = cpu_seconds() - cpu_start

    finally:
        stop_event.set()
        monitor.join()

    peak_memory = max(memory_samples)
    total_predictions = batches * len(X_eval)

    return {
        "benchmark_duration_seconds": elapsed,
        "completed_batches": batches,
        "total_predictions": total_predictions,
        "average_process_cpu_percent":
            cpu_used / elapsed * 100,
        "normalized_cpu_percent":
            cpu_used / elapsed * 100 / cpu_count,
        "cpu_time_seconds": cpu_used,
        "baseline_process_ram_mb":
            baseline / (1024 ** 2),
        "observed_peak_process_ram_mb":
            peak_memory / (1024 ** 2),
        "observed_additional_ram_mb":
            (peak_memory - baseline) / (1024 ** 2),
        "throughput_samples_per_second":
            total_predictions / elapsed,
        "average_batch_time_ms":
            elapsed * 1000 / batches
    }

for name, filename in models.items():

    print("\n" + "=" * 50)
    print("BENCHMARK:", name)
    print("=" * 50)

    metrics = benchmark(filename)
    results["models"][name] = metrics

    for key, value in metrics.items():
        print(f"{key}: {value}")

output_path = (
    Path(__file__).parent / "resource_results.json"
)

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=4)

print("\nResource benchmark completed successfully!")
print("Results saved to:", output_path)
