
import time
import joblib

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)
from prepare_data import X_train_processed, X_test_processed, y_train, y_test, preprocessor

# 1. Create Random Forest model
model = RandomForestClassifier(
    n_estimators=100,
    random_state=42,
    class_weight="balanced",
    n_jobs=-1
)

# 2. Train model
print("Training Random Forest...")
start_time = time.time()

model.fit(X_train_processed, y_train)

training_time = time.time() - start_time

# 3. Make predictions
start_time = time.time()
y_pred = model.predict(X_test_processed)
inference_time = time.time() - start_time

# 4. Evaluate model
print("\n========== RANDOM FOREST RESULTS ==========")

print("Accuracy:", accuracy_score(y_test, y_pred))
print("Precision:", precision_score(y_test, y_pred, zero_division=0))
print("Recall:", recall_score(y_test, y_pred, zero_division=0))
print("F1-score:", f1_score(y_test, y_pred, zero_division=0))

print("\nConfusion Matrix:")
print(confusion_matrix(y_test, y_pred))

print("\nClassification Report:")
print(classification_report(y_test, y_pred, zero_division=0))

print("Training time:", round(training_time, 2), "seconds")
print("Inference time:", round(inference_time, 4), "seconds")

# 5. Save model
joblib.dump(model, "detection/classical_ml/random_forest_model.pkl")

print("\nRandom Forest model saved successfully!")
joblib.dump(preprocessor, "detection/classical_ml/preprocessor.pkl")
