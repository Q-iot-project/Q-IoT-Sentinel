import time
import json
from pathlib import Path

import numpy as np

from qiskit.circuit.library import zz_feature_map
from qiskit_machine_learning.kernels import (
    FidelityStatevectorKernel
)

from sklearn.svm import SVC
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)

from prepare_quantum_data import (
    X_train_q,
    X_test_q,
    y_train,
    y_test,
    SEED
)

# 1. Create quantum feature map
feature_map = zz_feature_map(
    feature_dimension=X_train_q.shape[1],
    reps=2,
    entanglement="full"
)

# 2. Initialize quantum kernel
quantum_kernel = FidelityStatevectorKernel(
    feature_map=feature_map,
    shots=None,
    enforce_psd=True
)

print("\nQUANTUM KERNEL SVM")
print("-" * 45)
print("Qubits:", feature_map.num_qubits)
print("Feature map: ZZFeatureMap")
print("Simulator: Exact statevector")

# 3. Compute training kernel matrix
print("\nComputing training quantum kernel...")

start = time.perf_counter()

K_train = quantum_kernel.evaluate(X_train_q)

train_kernel_time = time.perf_counter() - start

assert K_train.shape == (
    len(y_train), len(y_train)
)
assert np.isfinite(K_train).all()
assert np.allclose(K_train, K_train.T)
assert np.allclose(np.diag(K_train), 1.0)

print("Training kernel shape:", K_train.shape)
print("Training kernel time:", train_kernel_time)

# 4. Train Quantum Kernel SVM
model = SVC(
    kernel="precomputed",
    C=1.0,
    class_weight="balanced",
    random_state=SEED
)

print("\nTraining Quantum Kernel SVM...")

start = time.perf_counter()

model.fit(K_train, y_train)

svm_fit_time = time.perf_counter() - start

training_time = train_kernel_time + svm_fit_time

# 5. Compute testing kernel matrix
print("\nComputing testing quantum kernel...")

start = time.perf_counter()

K_test = quantum_kernel.evaluate(
    X_test_q,
    X_train_q
)

test_kernel_time = time.perf_counter() - start

assert K_test.shape == (
    len(y_test), len(y_train)
)
assert np.isfinite(K_test).all()

print("Testing kernel shape:", K_test.shape)
print("Testing kernel time:", test_kernel_time)

# 6. Predict
start = time.perf_counter()

y_pred = model.predict(K_test)

prediction_time = time.perf_counter() - start

inference_time = test_kernel_time + prediction_time

# 7. Calculate metrics
cm = confusion_matrix(
    y_test, y_pred, labels=[0, 1]
)

tn, fp, fn, tp = cm.ravel()

fpr = fp / (fp + tn) if (fp + tn) else 0.0

results = {
    "model": "Quantum Kernel SVM",
    "random_seed": SEED,
    "training_samples": len(y_train),
    "testing_samples": len(y_test),
    "features": X_train_q.shape[1],
    "qubits": feature_map.num_qubits,
    "feature_map": "ZZFeatureMap",
    "repetitions": 2,
    "entanglement": "full",
    "simulator": "Exact statevector",
    "accuracy": float(
        accuracy_score(y_test, y_pred)
    ),
    "balanced_accuracy": float(
        balanced_accuracy_score(y_test, y_pred)
    ),
    "precision": float(
        precision_score(
            y_test, y_pred, zero_division=0
        )
    ),
    "recall": float(
        recall_score(
            y_test, y_pred, zero_division=0
        )
    ),
    "f1_score": float(
        f1_score(
            y_test, y_pred, zero_division=0
        )
    ),
    "false_positive_rate": float(fpr),
    "training_kernel_time_seconds": train_kernel_time,
    "svm_fit_time_seconds": svm_fit_time,
    "training_time_seconds": training_time,
    "testing_kernel_time_seconds": test_kernel_time,
    "prediction_time_seconds": prediction_time,
    "inference_time_seconds": inference_time,
    "inference_ms_per_sample": (
        inference_time * 1000 / len(y_test)
    ),
    "confusion_matrix": cm.tolist(),
    "parameters": model.get_params()
}

# 8. Display results
print("\nQUANTUM KERNEL SVM RESULTS")
print("-" * 45)

for key, value in results.items():
    print(f"{key}: {value}")

print("\nClassification Report:")

print(classification_report(
    y_test,
    y_pred,
    labels=[0, 1],
    target_names=["Normal", "Attack"],
    zero_division=0
))

# 9. Save results
output_path = (
    Path(__file__).resolve().parent
    / "quantum_svm_results.json"
)

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=4)

print("\nResults saved to:", output_path)