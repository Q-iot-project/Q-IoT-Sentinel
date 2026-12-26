import logging
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.rbac import require_admin
from app.core.security import verify_backend_token
from app.database import get_db
from app.models.db_models import Device, Prediction
from app.services import predictions

router = APIRouter(prefix="/api", tags=["Predictions"])
logger = logging.getLogger(__name__)


class NetworkInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    device_id: str = Field(pattern=r"^device[0-9]{2}$")
    features: dict[str, float] = Field(min_length=42, max_length=42)


@router.post("/predictions/network", dependencies=[Depends(require_admin)])
def network(data: NetworkInput, db: Session = Depends(get_db)):
    try:
        if db.get(Device, data.device_id) is None:
            raise HTTPException(404, "Device not registered")
        model = predictions.network_model()
        if set(data.features) != set(model.feature_names):
            raise HTTPException(422, "Network feature names do not match the model")
        result = model.predict(data.features)
        return predictions.persist(db, data.device_id, "network", result)
    except HTTPException:
        raise
    except Exception:
        db.rollback()
        logger.error("Network inference or persistence failed")
        raise HTTPException(503, "Network prediction unavailable") from None


@router.get("/detections", dependencies=[Depends(verify_backend_token)])
def detections(
    limit: int = Query(50, ge=1, le=500),
    source: Literal["sensor", "network"] | None = None,
    db: Session = Depends(get_db),
):
    try:
        query = select(Prediction)
        if source:
            query = query.where(Prediction.source == source)
        rows = db.scalars(query.order_by(
            Prediction.created_at.desc(), Prediction.prediction_id.desc()
        ).limit(limit))
        items = [predictions.serialize(row) for row in rows]
        return {"count": len(items), "detections": items}
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(503, "Predictions unavailable") from None
