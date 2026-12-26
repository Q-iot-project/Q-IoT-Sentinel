
from pathlib import Path
from .artifact_integrity import verified_artifact, ArtifactIntegrityError

import joblib
import numpy as np

from .sensor_features import (
    FEATURE_NAMES,
    extract_sensor_features,
)

MODEL_PATH = (
    Path(__file__).resolve().parent
    / "models"
    / "random_forest_sensor_model.pkl"
)


class SensorAnomalyPredictor:

    def __init__(self, model_path=MODEL_PATH):
        model_path = Path(model_path)

        if not model_path.is_file():
            raise FileNotFoundError(
                f"Sensor model not found: {model_path}"
            )

        if model_path.name != MODEL_PATH.name:
            raise ArtifactIntegrityError("Unexpected sensor model")
        with verified_artifact(model_path) as stream:
            self.model = joblib.load(stream)

        if self.model.n_features_in_ != 22:
            raise ValueError("Invalid model feature count.")

        if list(self.model.feature_names_in_) != FEATURE_NAMES:
            raise ValueError("Model feature order mismatch.")

        if list(self.model.classes_) != [0, 1]:
            raise ValueError("Invalid model classes.")

    def predict(self, readings):
        X = extract_sensor_features(readings)

        prediction = int(self.model.predict(X)[0])
        probabilities = self.model.predict_proba(X)[0]

        class_index = int(
            np.flatnonzero(
                self.model.classes_ == prediction
            )[0]
        )

        return {
            "prediction": prediction,
            "label": "attack" if prediction == 1 else "normal",
            "confidence": round(
                float(probabilities[class_index]), 4
            ),
        }
