import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field


class EquipmentCreate(BaseModel):
    name: str
    type: str
    location: str
    installed_date: date


class PredictionRead(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    reading_id: uuid.UUID
    status: str
    confidence: float
    reasoning: str
    recommended_action: str
    predicted_at: datetime


class SensorReadingCreate(BaseModel):
    equipment_id: uuid.UUID
    temperature_celsius: float = Field(ge=-50, le=500)
    vibration_mm_s: float = Field(ge=0, le=100)
    pressure_psi: float = Field(ge=0, le=5000)
    operating_hours: float = Field(ge=0)


class SensorReadingRead(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    equipment_id: uuid.UUID
    temperature_celsius: float
    vibration_mm_s: float
    pressure_psi: float
    operating_hours: float
    recorded_at: datetime
    prediction: PredictionRead | None = None


class EquipmentRead(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    name: str
    type: str
    location: str
    installed_date: date
    created_at: datetime
    latest_reading: SensorReadingRead | None = None
    latest_prediction: PredictionRead | None = None


class EquipmentDetail(BaseModel):
    model_config = {"from_attributes": True}

    id: uuid.UUID
    name: str
    type: str
    location: str
    installed_date: date
    created_at: datetime
    readings: list[SensorReadingRead] = []
