from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class SensorReading(BaseModel):
    soil_moisture: float = Field(allow_inf_nan=False)
    temperature: float = Field(allow_inf_nan=False)
    humidity: float = Field(allow_inf_nan=False)


class ReadingResponse(BaseModel):
    node_id: int
    sensor_data_id: int
    watering_state: Literal[0, 1]
    timestamp: datetime
