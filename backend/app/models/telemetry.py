from pydantic import BaseModel, Field, ConfigDict


class TelemetryInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    device_id: str = Field(
        pattern=r"^device[0-9]{2}$"
    )

    temperature: float = Field(
        ge=-40,
        le=150
    )

    humidity: float = Field(
        ge=0,
        le=100
    )

    timestamp: int = Field(gt=0)

    signature: str = Field(
        pattern=r"^[a-f0-9]{64}$"
    )
