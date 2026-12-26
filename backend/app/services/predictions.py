"""Inference only on authenticated inputs. Never synthesize missing readings."""
from functools import lru_cache
from uuid import uuid4

from sqlalchemy import select

from app.models.db_models import Prediction, Telemetry


@lru_cache(maxsize=1)
def sensor_model():
    from app.ai.sensor_predictor import SensorAnomalyPredictor
    return SensorAnomalyPredictor()


def network_model():
    from app.ai.predictor import predictor
    return predictor


def persist(db, device_id, source, result, telemetry_id=None):
    row = Prediction(prediction_id=str(uuid4()), device_id=device_id,
                     source=source, label=result["label"], score=result["confidence"],
                     telemetry_id=telemetry_id)
    db.add(row)
    db.flush()
    response = serialize(row)
    db.commit()
    return response


def serialize(row):
    return {
        "prediction_id": row.prediction_id,
        "device_id": row.device_id,
        "telemetry_id": row.telemetry_id,
        "source": row.source,
        "model_type": "Classical ML",
        "model_version": f"{row.source}-rf-v1",
        "prediction": row.label.capitalize(),
        "score": row.score,
        "score_type": "uncalibrated class score",
        "timestamp": row.created_at.isoformat(),
    }


def predict_sensor(db, record):
    # Anchor the rolling window to this insert, even with concurrent writers.
    rows = list(db.scalars(select(Telemetry).where(
        Telemetry.device_id == record.device_id,
        Telemetry.sensor_id == record.sensor_id,
        Telemetry.id <= record.id,
    ).order_by(Telemetry.id.desc()).limit(20)))
    if len(rows) != 20 or any(a.timestamp - b.timestamp != 1
                              for a, b in zip(rows, rows[1:])):
        return None
    fields = ("device_id", "sensor_id", "sensor_type", "value", "unit", "timestamp")
    readings = [{key: getattr(row, key) for key in fields} for row in reversed(rows)]
    result = sensor_model().predict(readings)
    return persist(db, record.device_id, "sensor", result, record.id)
