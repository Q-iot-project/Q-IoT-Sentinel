import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# 1. Load experiment results
with open(
    BASE_DIR / "classical_baseline_results.json",
    encoding="utf-8"
) as f:
    classical = json.load(f)

with open(
    BASE_DIR / "quantum_svm_results.json",
    encoding="utf-8"
) as f:
    quantum = json.load(f)

# 2. Verify matching experiment settings
for key in [
    "random_seed",
    "training_samples",
    "testing_samples",
    "features"
]:
    assert classical[key] == quantum[key], (
        f"Experiment mismatch: {key}"
    )

for key in ["C", "class_weight", "random_state"]:
    assert (
        classical["parameters"][key]
        == quantum["parameters"][key]
    ), f"Parameter mismatch: {key}"

# 3. Compare classification metrics
metrics = [
    "accuracy",
    "balanced_accuracy",
    "precision",
    "recall",
    "f1_score",
    "false_positive_rate"
]

comparison = {}

print("\nCLASSICAL VS QUANTUM SVM")
print("=" * 78)

print(
    f"{'Metric':<25}"
    f"{'Classical':>12}"
    f"{'Quantum':>12}"
    f"{'Diff (pp)':>14}"
    f"{'Better':>12}"
)

print("-" * 78)

for metric in metrics:
    c = classical[metric]
    q = quantum[metric]

    difference = (q - c) * 100

    if abs(q - c) < 1e-12:
        better = "Equal"
    elif metric == "false_positive_rate":
        better = "Quantum" if q < c else "Classical"
    else:
        better = "Quantum" if q > c else "Classical"

    comparison[metric] = {
        "classical": c,
        "quantum": q,
        "difference_percentage_points": difference,
        "better": better
    }

    print(
        f"{metric:<25}"
        f"{c * 100:>11.2f}%"
        f"{q * 100:>11.2f}%"
        f"{difference:>+14.2f}"
        f"{better:>12}"
    )

# 4. Compare execution time
training_ratio = (
    quantum["training_time_seconds"]
    / classical["training_time_seconds"]
)

inference_ratio = (
    quantum["inference_time_seconds"]
    / classical["inference_time_seconds"]
)

print("\nEXECUTION TIME")
print("-" * 45)

print(
    "Classical training:",
    classical["training_time_seconds"], "seconds"
)

print(
    "Quantum training:",
    quantum["training_time_seconds"], "seconds"
)

print(f"Quantum training time ratio: {training_ratio:.2f}x")
print(f"Quantum inference time ratio: {inference_ratio:.2f}x")

# 5. False positive reduction
c_fpr = classical["false_positive_rate"]
q_fpr = quantum["false_positive_rate"]

fpr_reduction = (
    (c_fpr - q_fpr) / c_fpr * 100
    if c_fpr > 0 else None
)

if fpr_reduction is not None:
    print(
        f"\nRelative FPR reduction: "
        f"{fpr_reduction:.2f}%"
    )

# 6. Compare confusion matrices
print("\nCONFUSION MATRICES")
print("-" * 45)

print("Classical:", classical["confusion_matrix"])
print("Quantum:", quantum["confusion_matrix"])

# 7. Save comparison
report = {
    "experiment": {
        "random_seed": classical["random_seed"],
        "training_samples": classical["training_samples"],
        "testing_samples": classical["testing_samples"],
        "features": classical["features"],
        "qubits": quantum["qubits"],
        "matching_settings_verified": True
    },
    "classification_comparison": comparison,
    "execution_time": {
        "training_time_ratio": training_ratio,
        "inference_time_ratio": inference_ratio
    },
    "relative_fpr_reduction_percent": fpr_reduction,
    "confusion_matrices": {
        "classical": classical["confusion_matrix"],
        "quantum": quantum["confusion_matrix"]
    },
    "limitations": [
        "Small experimental dataset",
        "Single train-test split",
        "Class imbalance",
        "Four PCA-reduced features",
        "Exact statevector simulation",
        "Single-run timing measurements",
        "No demonstrated general quantum advantage"
    ]
}

output_path = BASE_DIR / "comparison_results.json"

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=4)

print("\nComparison completed successfully.")
print("Results saved to:", output_path)