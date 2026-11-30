
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class TelemetryInput(BaseModel):

    model_config = ConfigDict(extra="forbid")

    device_id: str = Field(
        pattern=r"^device[0-9]{2}$"
    )

    sensor_id: str = Field(
        min_length=1,
        max_length=64
    )

    sensor_type: Literal[
        "temperature",
        "pressure",
        "water-flow"
    ]

    value: float = Field(
        allow_inf_nan=False
    )

    unit: Literal[
        "C",
        "bar",
        "L/min"
    ]

    timestamp: int = Field(gt=0)

    signature: str = Field(
        pattern=r"^[a-f0-9]{64}$"
    )
