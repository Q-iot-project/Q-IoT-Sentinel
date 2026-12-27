import time
import json
from pathlib import Path

from sklearn.svm import SVC
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
    balanced_accuracy_score
)

from prepare_quantum_data import (
    X_train_q,
    X_test_q,
    y_train,
    y_test,
    SEED
)

# 1. Initialize classical SVM
model = SVC(
    kernel="rbf",
    C=1.0,
    gamma="scale",
    class_weight="balanced",
    random_state=SEED
)

# 2. Train model
start = time.perf_counter()

model.fit(X_train_q, y_train)

training_time = time.perf_counter() - start

# 3. Predict
start = time.perf_counter()

y_pred = model.predict(X_test_q)

inference_time = time.perf_counter() - start

# 4. Calculate evaluation metrics
cm = confusion_matrix(
    y_test, y_pred, labels=[0, 1]
)

tn, fp, fn, tp = cm.ravel()

fpr = fp / (fp + tn) if (fp + tn) else 0.0

results = {
    "model": "Classical RBF Kernel SVM",
    "random_seed": SEED,
    "training_samples": len(y_train),
    "testing_samples": len(y_test),
    "features": X_train_q.shape[1],
    "accuracy": float(accuracy_score(y_test, y_pred)),
    "balanced_accuracy": float(
        balanced_accuracy_score(y_test, y_pred)
    ),
    "precision": float(
        precision_score(y_test, y_pred, zero_division=0)
    ),
    "recall": float(
        recall_score(y_test, y_pred, zero_division=0)
    ),
    "f1_score": float(
        f1_score(y_test, y_pred, zero_division=0)
    ),
    "false_positive_rate": float(fpr),
    "training_time_seconds": training_time,
    "inference_time_seconds": inference_time,
    "inference_ms_per_sample": (
        inference_time * 1000 / len(y_test)
    ),
    "confusion_matrix": cm.tolist(),
    "parameters": model.get_params()
}

# 5. Display results
print("\nCLASSICAL RBF SVM RESULTS")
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

# 6. Save results
output_path = (
    Path(__file__).resolve().parent
    / "classical_baseline_results.json"
)

with open(output_path, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=4)

print("\nResults saved to:", output_path)