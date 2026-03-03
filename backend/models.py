import uuid
from datetime import date, datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Equipment(Base):
    __tablename__ = "equipment"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100))
    type: Mapped[str] = mapped_column(String(50))
    location: Mapped[str] = mapped_column(String(100))
    installed_date: Mapped[date]
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    readings: Mapped[list["SensorReading"]] = relationship(
        back_populates="equipment", order_by="desc(SensorReading.recorded_at)"
    )


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    equipment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("equipment.id"))
    temperature_celsius: Mapped[float]
    vibration_mm_s: Mapped[float]
    pressure_psi: Mapped[float]
    operating_hours: Mapped[float]
    recorded_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    equipment: Mapped["Equipment"] = relationship(back_populates="readings")
    prediction: Mapped["Prediction | None"] = relationship(
        back_populates="reading", uselist=False
    )


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    reading_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sensor_readings.id"), unique=True
    )
    status: Mapped[str] = mapped_column(String(20))
    confidence: Mapped[float]
    reasoning: Mapped[str]
    recommended_action: Mapped[str]
    predicted_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    reading: Mapped["SensorReading"] = relationship(back_populates="prediction")
