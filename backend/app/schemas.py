from enum import Enum
from typing import Dict, Union

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


class SensorType(str, Enum):
    temperature = "temperature"
    humidity = "humidity"
    motion = "motion"
    door = "door"
    power = "power"
    pressure = "pressure"


class SensorEventIn(BaseModel):
    """الحدث كما يرسله المحاكي (مسودة v0.1)"""

    model_config = ConfigDict(extra="forbid")  # يرفض أي حقل غير معروف

    device_id: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_\-:.]+$")
    timestamp: AwareDatetime  # لازم يكون فيه منطقة زمنية، مثل Z
    sensor_type: SensorType
    value: float = Field(allow_inf_nan=False)
    unit: str = Field(min_length=1, max_length=16)
    metadata: Dict[str, Union[str, int, float, bool]] = Field(default_factory=dict)