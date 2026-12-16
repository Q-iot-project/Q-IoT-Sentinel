import hashlib
import importlib
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
import qiskit
import qiskit_machine_learning
import qiskit_aer

import prepare_quantum_data as data


# 1. Calculate file fingerprint
def hash_file(path):

    sha = hashlib.sha256()

    with open(path, "rb") as f:
        for block in iter(
            lambda: f.read(1024 * 1024), b""
        ):
            sha.update(block)

    return sha.hexdigest()


# 2. Calculate array fingerprint
def hash_array(array):

    array = np.ascontiguousarray(array)

    sha = hashlib.sha256()

    sha.update(str(array.shape).encode())
    sha.update(str(array.dtype).encode())
    sha.update(array.tobytes())

    return sha.hexdigest()


# 3. Capture experiment fingerprints
def capture_fingerprints(module):

    return {
        "dataset_sha256": hash_file(
            module.DATA_PATH
        ),
        "preparation_script_sha256": hash_file(
            Path(module.__file__)
        ),
        "feature_names": module.X.columns.tolist(),
        "training_indices_sha256": hash_array(
            module.train_small
        ),
        "testing_indices_sha256": hash_array(
            module.test_small
        ),
        "training_features_sha256": hash_array(
            module.X_train_q
        ),
        "testing_features_sha256": hash_array(
            module.X_test_q
        ),
        "training_labels_sha256": hash_array(
            module.y_train
        ),
        "testing_labels_sha256": hash_array(
            module.y_test
        ),
        "feature_group_overlap": len(
            module.overlap
        ),
        "training_samples": len(module.y_train),
        "testing_samples": len(module.y_test),
        "features": module.N_FEATURES,
        "random_seed": module.SEED
    }


# 4. Capture first preparation
print("\nCapturing first preparation...")

first_run = capture_fingerprints(data)


# 5. Repeat data preparation
print("\nRepeating data preparation...")

data = importlib.reload(data)

second_run = capture_fingerprints(data)


# 6. Verify reproducibility
print("\nREPRODUCIBILITY VERIFICATION")
print("=" * 60)

checks = {}

for key in first_run:

    matches = first_run[key] == second_run[key]

    checks[key] = matches

    print(
        f"{key}: "
        f"{'PASS' if matches else 'FAIL'}"
    )

assert all(checks.values()), (
    "Reproducibility verification failed!"
)

assert first_run["feature_group_overlap"] == 0

assert len(
    set(data.train_small)
    & set(data.test_small)
) == 0

print("\nTraining indices overlap: 0")
print("Feature group overlap: 0")

print("\nDataset SHA-256:")
print(first_run["dataset_sha256"])


# 7. Record environment
report = {
    "verification_passed": True,
    "checks": checks,
    "fingerprints": first_run,
    "environment": {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scikit_learn": sklearn.__version__,
        "qiskit": qiskit.__version__,
        "qiskit_machine_learning": (
            qiskit_machine_learning.__version__
        ),
        "qiskit_aer": qiskit_aer.__version__
    },
    "limitations": [
        "Verification performed in the same environment",
        "Fixed random seed and dataset split",
        "Historical model runs did not record fingerprints",
        "Cross-platform reproducibility not verified",
        "Model prediction reproducibility not yet verified"
    ]
}


# 8. Save verification report
output_path = (
    Path(__file__).resolve().parent
    / "reproducibility_results.json"
)

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=4)

print("\nAll reproducibility checks passed.")
print("Results saved to:", output_path)