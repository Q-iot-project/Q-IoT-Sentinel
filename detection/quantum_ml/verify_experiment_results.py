import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

REFERENCE_PATH = Path(__file__).resolve().parent / "repeated_experiment_reference.json"

CURRENT_PATH = (
    BASE_DIR / "repeated_experiment_results.json"
)


# 1. Load both experiment reports
with open(REFERENCE_PATH, encoding="utf-8") as f:
    reference = json.load(f)

with open(CURRENT_PATH, encoding="utf-8") as f:
    current = json.load(f)


# 2. Verify experiment settings
assert (
    reference["experiment_settings"]
    == current["experiment_settings"]
), "Experiment settings mismatch!"

print("\nFINAL EXPERIMENT VERIFICATION")
print("=" * 60)

print("Experiment settings: PASS")

assert len(reference["experiments"]) == 5
assert len(current["experiments"]) == 5


# 3. Classification metrics to verify
metrics = [
    "accuracy",
    "balanced_accuracy",
    "precision",
    "recall",
    "f1_score",
    "false_positive_rate",
    "confusion_matrix",
    "predictions_sha256"
]

verification = []


# 4. Compare all five experiments
for old, new in zip(
    reference["experiments"],
    current["experiments"]
):

    seed = old["seed"]

    print(f"\nSEED: {seed}")
    print("-" * 45)

    assert seed == new["seed"]

    assert (
        old["fingerprints"]
        == new["fingerprints"]
    ), f"Data fingerprint mismatch: {seed}"

    print("Data fingerprints: PASS")

    assert (
        old["feature_group_overlap"]
        == new["feature_group_overlap"]
        == 0
    )

    print("Feature group overlap: 0")

    checks = {
        "seed": seed,
        "data_fingerprints_match": True,
        "feature_group_overlap": 0
    }

    for model in ["classical", "quantum"]:

        for metric in metrics:

            assert (
                old[model][metric]
                == new[model][metric]
            ), (
                f"Mismatch: seed={seed}, "
                f"model={model}, metric={metric}"
            )

        checks[f"{model}_metrics_match"] = True
        checks[f"{model}_predictions_match"] = True

        print(f"{model.upper()} metrics: PASS")
        print(f"{model.upper()} predictions: PASS")

    verification.append(checks)


# 5. Verify aggregate classification results
for model in ["classical", "quantum"]:

    for metric in metrics[:6]:

        assert (
            reference["summary"][model][metric]
            == current["summary"][model][metric]
        )

for key in [
    "quantum_lower_fpr_count",
    "quantum_higher_balanced_accuracy_count"
]:
    assert reference[key] == current[key]

print("\nAggregate classification results: PASS")


# 6. Save verification report
report = {
    "verification_passed": True,
    "experiments_verified": len(verification),
    "experiment_settings_match": True,
    "aggregate_classification_results_match": True,
    "all_data_fingerprints_match": True,
    "all_classical_predictions_match": True,
    "all_quantum_predictions_match": True,
    "execution_time_equality_required": False,
    "individual_experiments": verification,
    "limitations": [
        "Verification performed on the same machine",
        "Verification performed in the same environment",
        "Execution times may vary between runs",
        "Cross-platform reproducibility not verified",
        "Experiments share a fixed outer split",
        "No demonstrated general quantum advantage"
    ]
}

output_path = (
    BASE_DIR / "experiment_verification_results.json"
)

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=4)

print("\n" + "=" * 60)
print("ALL EXPERIMENT VERIFICATION CHECKS PASSED")
print("Experiments verified:", len(verification))
print("Classical predictions: IDENTICAL")
print("Quantum predictions: IDENTICAL")
print("Data fingerprints: IDENTICAL")
print("Results saved to:", output_path)