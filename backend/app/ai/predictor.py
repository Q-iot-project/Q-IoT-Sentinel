
from pathlib import Path

import joblib
import pandas as pd

from .artifact_integrity import load_approved_pair


# Paths to the trained model and preprocessor
AI_DIR = Path(__file__).resolve().parent
MODEL_DIR = AI_DIR / "models"

MODEL_PATH = MODEL_DIR / "random_forest_model.pkl"
PREPROCESSOR_PATH = MODEL_DIR / "preprocessor.pkl"


class IoTAttackPredictor:
    """Predict normal or attack traffic using the trained Random Forest model."""

    def __init__(self):
        if not MODEL_PATH.exists():
            raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

        if not PREPROCESSOR_PATH.exists():
            raise FileNotFoundError(
                f"Preprocessor not found: {PREPROCESSOR_PATH}"
            )

        self.model, self.preprocessor = load_approved_pair(
            MODEL_PATH, PREPROCESSOR_PATH, joblib.load
        )

        self.feature_names = list(self.preprocessor.feature_names_in_)

        if len(self.feature_names) != 42:
            raise ValueError(
                f"Expected 42 features, found {len(self.feature_names)}"
            )

    def predict(self, features: dict) -> dict:
        """
        Predict whether a network traffic sample is normal or an attack.

        Args:
            features: Dictionary containing all 42 trained feature names.

        Returns:
            Dictionary containing prediction and confidence.
        """

        if not isinstance(features, dict):
            raise TypeError("Features must be provided as a dictionary.")

        missing_features = [
            name for name in self.feature_names if name not in features
        ]

        extra_features = [
            name for name in features if name not in self.feature_names
        ]

        if missing_features or extra_features:
            raise ValueError({
                "missing_features": missing_features,
                "extra_features": extra_features,
            })

        # Preserve the exact feature order used during training.
        input_data = pd.DataFrame(
            [[features[name] for name in self.feature_names]],
            columns=self.feature_names,
        )

        # Apply the same preprocessing used during training.
        processed_data = self.preprocessor.transform(input_data)

        prediction = int(self.model.predict(processed_data)[0])
        probabilities = self.model.predict_proba(processed_data)[0]

        confidence = float(probabilities[prediction])

        return {
            "prediction": prediction,
            "label": "attack" if prediction == 1 else "normal",
            "confidence": round(confidence, 4),
        }


# Shared predictor instance
predictor = IoTAttackPredictor()
