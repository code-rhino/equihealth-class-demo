"""Seed the database with sample equipment and readings."""

import asyncio
from datetime import date, datetime, timedelta

from backend.database import SessionLocal, engine
from backend.models import Base, Equipment, SensorReading
from backend.ollama_client import analyze_reading
from backend.models import Prediction


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # Check if already seeded
    if db.query(Equipment).count() > 0:
        print("Database already seeded. Skipping.")
        db.close()
        return

    print("Seeding database...")

    # Create equipment
    cnc = Equipment(
        name="CNC Machine #1",
        type="CNC Milling Machine",
        location="Building A, Bay 3",
        installed_date=date(2021, 3, 15),
    )
    press = Equipment(
        name="Hydraulic Press #2",
        type="Hydraulic Press",
        location="Building B, Bay 1",
        installed_date=date(2019, 8, 22),
    )
    conveyor = Equipment(
        name="Conveyor Motor #5",
        type="Electric Motor",
        location="Building A, Line 2",
        installed_date=date(2022, 11, 5),
    )

    db.add_all([cnc, press, conveyor])
    db.commit()
    db.refresh(cnc)
    db.refresh(press)
    db.refresh(conveyor)

    now = datetime.utcnow()

    # CNC Machine readings - gradual temperature/vibration increase (developing issue)
    cnc_readings_data = [
        {"temp": 55, "vib": 2.1, "psi": 145, "hours": 4200},
        {"temp": 62, "vib": 3.5, "psi": 148, "hours": 4350},
        {"temp": 71, "vib": 5.2, "psi": 146, "hours": 4500},
        {"temp": 78, "vib": 7.8, "psi": 150, "hours": 4650},
        {"temp": 85, "vib": 9.1, "psi": 152, "hours": 4800},
    ]

    # Hydraulic Press - one value slightly elevated (warning scenario)
    press_readings_data = [
        {"temp": 45, "vib": 1.8, "psi": 2200, "hours": 8100},
        {"temp": 47, "vib": 2.0, "psi": 2250, "hours": 8250},
        {"temp": 48, "vib": 1.9, "psi": 2280, "hours": 8400},
        {"temp": 50, "vib": 2.2, "psi": 2310, "hours": 8550},
        {"temp": 52, "vib": 5.5, "psi": 2350, "hours": 8700},
    ]

    # Conveyor Motor - all normal (healthy baseline)
    conveyor_readings_data = [
        {"temp": 38, "vib": 1.2, "psi": 28, "hours": 2800},
        {"temp": 37, "vib": 1.3, "psi": 29, "hours": 2950},
        {"temp": 39, "vib": 1.1, "psi": 27, "hours": 3100},
        {"temp": 38, "vib": 1.4, "psi": 28, "hours": 3250},
        {"temp": 37, "vib": 1.2, "psi": 29, "hours": 3400},
    ]

    all_readings = []
    equipment_map = {
        cnc.id: ("CNC Milling Machine", cnc_readings_data),
        press.id: ("Hydraulic Press", press_readings_data),
        conveyor.id: ("Electric Motor", conveyor_readings_data),
    }

    for eq_id, (eq_type, readings_data) in equipment_map.items():
        for i, rd in enumerate(readings_data):
            reading = SensorReading(
                equipment_id=eq_id,
                temperature_celsius=rd["temp"],
                vibration_mm_s=rd["vib"],
                pressure_psi=rd["psi"],
                operating_hours=rd["hours"],
                recorded_at=now - timedelta(hours=(4 - i) * 24),
            )
            db.add(reading)
            all_readings.append((reading, eq_type, readings_data, i))

    db.commit()

    # Generate AI predictions for the latest reading of each equipment
    print("Generating AI predictions for latest readings...")

    async def generate_predictions():
        for reading, eq_type, readings_data, idx in all_readings:
            if idx != len(readings_data) - 1:
                continue  # Only predict on latest reading

            db.refresh(reading)

            # Build recent readings context (prior readings)
            recent = [
                {
                    "temperature_celsius": rd["temp"],
                    "vibration_mm_s": rd["vib"],
                    "pressure_psi": rd["psi"],
                    "operating_hours": rd["hours"],
                }
                for rd in readings_data[:-1]
            ]

            analysis = await analyze_reading(
                equipment_type=eq_type,
                temperature_celsius=reading.temperature_celsius,
                vibration_mm_s=reading.vibration_mm_s,
                pressure_psi=reading.pressure_psi,
                operating_hours=reading.operating_hours,
                recent_readings=recent,
            )

            prediction = Prediction(
                reading_id=reading.id,
                status=analysis["status"],
                confidence=analysis["confidence"],
                reasoning=analysis["reasoning"],
                recommended_action=analysis["recommended_action"],
            )
            db.add(prediction)
            print(f"  {eq_type}: {analysis['status']} ({analysis['confidence']:.0%})")

        db.commit()

    asyncio.run(generate_predictions())

    print(f"Seeded: 3 equipment, {len(all_readings)} readings, 3 predictions")
    db.close()


if __name__ == "__main__":
    seed()
