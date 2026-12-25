
from pathlib import Path
import sys
import json
import time
import platform
import threading
import hashlib

import numpy as np
import pandas as pd
import psutil
import sklearn

from prepare_sensor_data import prepare_sensor_data
from train_sensor_models import create_models


ROOT = Path(__file__).resolve().parents[2]

OUTPUT_DIR = (
    ROOT / "data" / "raw" / "sensor_ml_outputs"
)

REPETITIONS = 3
INFERENCE_DURATION = 5.0
MEMORY_INTERVAL = 0.01

PROCESS = psutil.Process()

CPU_COUNT = psutil.cpu_count(
    logical=True
) or 1


def get_memory_mib():

    return (
        PROCESS.memory_info().rss
        / (1024 ** 2)
    )


def get_cpu_time():

    cpu = PROCESS.cpu_times()

    return cpu.user + cpu.system


def measure_operation(operation):

    baseline_memory = get_memory_mib()

    memory_samples = [baseline_memory]

    stop_event = threading.Event()

    def monitor_memory():

        while not stop_event.is_set():

            memory_samples.append(
                get_memory_mib()
            )

            stop_event.wait(MEMORY_INTERVAL)

    monitor = threading.Thread(
        target=monitor_memory,
        daemon=True
    )

    monitor.start()

    cpu_start = get_cpu_time()
    start = time.perf_counter()

    try:

        output = operation()

    finally:

        elapsed = time.perf_counter() - start

        cpu_used = (
            get_cpu_time() - cpu_start
        )

        memory_samples.append(
            get_memory_mib()
        )

        stop_event.set()
        monitor.join()

    peak_memory = max(memory_samples)

    cpu_percent = (
        100 * cpu_used / elapsed
        if elapsed > 0
        else 0.0
    )

    metrics = {
        "elapsed_seconds": elapsed,

        "cpu_time_seconds": cpu_used,

        "process_cpu_percent": cpu_percent,

        "normalized_cpu_percent": (
            cpu_percent / CPU_COUNT
        ),

        "baseline_rss_mib": baseline_memory,

        "peak_sampled_rss_mib": peak_memory,

        "additional_sampled_rss_mib": (
            max(
                0.0,
                peak_memory - baseline_memory
            )
        )
    }

    return output, metrics


def benchmark_training(
    model,
    X_train,
    y_train
):

    def operation():

        return model.fit(
            X_train,
            y_train
        )

    _, metrics = measure_operation(
        operation
    )

    return metrics


def benchmark_inference(
    model,
    X_test
):

    model.predict(X_test.iloc[:100])

    def operation():

        start = time.perf_counter()

        batches = 0

        while (
            time.perf_counter() - start
            < INFERENCE_DURATION
        ):

            model.predict(X_test)

            batches += 1

        return batches

    batches, metrics = measure_operation(
        operation
    )

    total_predictions = (
        batches * len(X_test)
    )

    elapsed = metrics["elapsed_seconds"]

    metrics["batches"] = batches

    metrics["total_predictions"] = (
        total_predictions
    )

    metrics["predictions_per_second"] = (
        total_predictions / elapsed
    )

    metrics["average_batch_ms"] = (
        elapsed * 1000 / batches
    )

    metrics["average_ms_per_prediction"] = (
        elapsed * 1000 / total_predictions
    )

    return metrics


def summarize_measurements(measurements):

    summary = {}

    for key in measurements[0]:

        values = [
            measurement[key]
            for measurement in measurements
        ]

        summary[key] = {
            "median": float(np.median(values)),

            "mean": float(np.mean(values)),

            "std": float(
                np.std(values, ddof=1)
            ),

            "min": float(np.min(values)),

            "max": float(np.max(values))
        }

    return summary


def main():

    if len(sys.argv) != 2:

        raise ValueError(
            "Provide the verified dataset path."
        )

    data_path = Path(sys.argv[1])

    if not data_path.is_file():

        raise FileNotFoundError(
            f"Dataset not found: {data_path}"
        )

    dataset = pd.read_csv(data_path)

    prepared = prepare_sensor_data(dataset)

    X_train = prepared["X_train"]
    y_train = prepared["y_train"]
    X_test = prepared["X_test"]

    if prepared["run_overlap"] != 0:

        raise RuntimeError(
            "Simulation run leakage detected."
        )

    if prepared["sequence_overlap"] != 0:

        raise RuntimeError(
            "Sequence leakage detected."
        )

    if len(prepared["feature_names"]) != 22:

        raise RuntimeError(
            "Unexpected number of features."
        )

    results = {
        "experiment": (
            "Sensor ML Resource Benchmark"
        ),

        "dataset": {
            "filename": data_path.name,

            "sha256": hashlib.sha256(
                data_path.read_bytes()
            ).hexdigest(),

            "total_records": len(dataset)
        },

        "environment": {
            "python": platform.python_version(),

            "platform": platform.platform(),

            "processor": platform.processor(),

            "logical_cpu_count": CPU_COUNT,

            "physical_cpu_count": psutil.cpu_count(
                logical=False
            ),

            "total_ram_mib": (
                psutil.virtual_memory().total
                / (1024 ** 2)
            ),

            "psutil": psutil.__version__,

            "numpy": np.__version__,

            "pandas": pd.__version__,

            "scikit_learn": sklearn.__version__
        },

        "settings": {
            "repetitions": REPETITIONS,

            "minimum_inference_seconds": (
                INFERENCE_DURATION
            ),

            "memory_sampling_interval_seconds": (
                MEMORY_INTERVAL
            )
        },

        "split": {
            "training_runs": sorted(
                map(str, prepared["train_runs"])
            ),

            "testing_runs": sorted(
                map(str, prepared["test_runs"])
            ),

            "training_samples": len(X_train),

            "testing_samples": len(X_test),

            "number_of_features": len(
                prepared["feature_names"]
            ),

            "run_overlap": prepared["run_overlap"],

            "sequence_overlap": (
                prepared["sequence_overlap"]
            )
        },

        "limitations": [
            "Memory measurements represent process-wide RSS.",
            "Short memory peaks may be missed.",
            "CPU usage can exceed 100 percent.",
            "Models are benchmarked in the same process.",
            "Short CPU measurements may have limited resolution.",
            "Feature extraction and network latency are excluded."
        ],

        "models": {}
    }

    for model_name in create_models():

        training_measurements = []

        inference_measurements = []

        print("\n" + "=" * 65)
        print("BENCHMARKING:", model_name)
        print("=" * 65)

        for repetition in range(
            1, REPETITIONS + 1
        ):

            print(
                f"\nRepetition "
                f"{repetition}/{REPETITIONS}"
            )

            model = create_models()[model_name]

            training = benchmark_training(
                model,
                X_train,
                y_train
            )

            inference = benchmark_inference(
                model,
                X_test
            )

            training_measurements.append(
                training
            )

            inference_measurements.append(
                inference
            )

            print("\nTraining:")

            print(
                json.dumps(
                    training,
                    indent=4
                )
            )

            print("\nInference:")

            print(
                json.dumps(
                    inference,
                    indent=4
                )
            )

            del model

        results["models"][model_name] = {
            "training_measurements": (
                training_measurements
            ),

            "inference_measurements": (
                inference_measurements
            ),

            "training_summary": (
                summarize_measurements(
                    training_measurements
                )
            ),

            "inference_summary": (
                summarize_measurements(
                    inference_measurements
                )
            )
        }

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        OUTPUT_DIR /
        "sensor_resource_results.json"
    )

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            results,
            file,
            indent=4,
            default=str
        )

    print("\n" + "=" * 65)
    print("RESOURCE BENCHMARK SUMMARY")
    print("=" * 65)

    for model_name, result in results["models"].items():

        print("\nMODEL:", model_name)

        for phase in ["training", "inference"]:

            print("\nPHASE:", phase)

            summary = result[
                phase + "_summary"
            ]

            for metric, statistics in summary.items():

                print(
                    f"{metric}: "
                    f"{statistics['median']:.6f}"
                )

    print("\nResults saved:", output_path)

    print("\nRESOURCE BENCHMARK COMPLETED")


if __name__ == "__main__":

    main()
