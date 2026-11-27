
import pytest

from app.ai.predictor import predictor

def test_model_loaded():
    assert predictor.model is not None
    assert predictor.preprocessor is not None
    assert len(predictor.feature_names) == 42


def test_prediction_returns_valid_result():
    features = {
        name: 0 for name in predictor.feature_names
    }

    result = predictor.predict(features)

    assert result["prediction"] in (0, 1)
    assert result["label"] in ("normal", "attack")
    assert 0.0 <= result["confidence"] <= 1.0


def test_missing_feature_is_rejected():
    features = {
        name: 0 for name in predictor.feature_names
    }

    features.pop(predictor.feature_names[0])

    with pytest.raises(ValueError):
        predictor.predict(features)


def test_extra_feature_is_rejected():
    features = {
        name: 0 for name in predictor.feature_names
    }

    features["unknown.feature"] = 0

    with pytest.raises(ValueError):
        predictor.predict(features)


def test_non_dictionary_input_is_rejected():
    with pytest.raises(TypeError):
        predictor.predict([0] * 42)