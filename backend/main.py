import csv
import io
import json
import logging
import time
import uuid

from fastapi import Depends, FastAPI, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload

from backend.database import engine, get_db
from backend.models import Base, Equipment, Prediction, SensorReading
from backend.notifications import simulate_email_alert
from backend.ollama_client import analyze_reading, analyze_reading_stream
from backend.schemas import (
    EquipmentCreate,
    EquipmentDetail,
    EquipmentRead,
    SensorReadingCreate,
    SensorReadingRead,
)

# ──────────────────────────────────────────────────────────────
#  LOGGING SETUP
#  We configure Python's built-in logging module so every print
#  goes to the terminal with a timestamp. In production you'd
#  send these to a file or log aggregator — for learning, the
#  terminal is perfect.
# ──────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="\033[90m%(asctime)s\033[0m %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("equihealth.api")

# Create tables on startup
logger.info("[STARTUP] Creating database tables if they don't exist (Base.metadata.create_all)")
logger.info("[STARTUP] This reads your SQLAlchemy models and runs CREATE TABLE IF NOT EXISTS for each one")
Base.metadata.create_all(bind=engine)
logger.info("[STARTUP] Database tables ready")

app = FastAPI(title="EquiHealth - Equipment Health Monitor")


# ──────────────────────────────────────────────────────────────
#  WEBSOCKET CONNECTION MANAGER
#  Keeps a list of all active WebSocket connections so we can
#  broadcast messages to every connected browser tab.
#  This is an in-memory list — in production with multiple
#  servers, you'd use Redis pub/sub to coordinate between them.
# ──────────────────────────────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"[WEBSOCKET] Client connected — {len(self.active_connections)} total connections")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
        logger.info(f"[WEBSOCKET] Client disconnected — {len(self.active_connections)} total connections")

    async def broadcast(self, message: dict):
        """Send a JSON message to ALL connected clients."""
        logger.info(f"[WEBSOCKET] Broadcasting to {len(self.active_connections)} clients: {message.get('type', 'unknown')}")
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                logger.info("[WEBSOCKET] Failed to send to a client — they may have disconnected")


ws_manager = ConnectionManager()

# ──────────────────────────────────────────────────────────────
#  CORS MIDDLEWARE
#  The browser blocks requests from localhost:3000 (frontend)
#  to localhost:8000 (backend) by default — this is a security
#  feature called "Same-Origin Policy." CORS middleware tells
#  the browser "it's OK, I trust requests from this origin."
# ──────────────────────────────────────────────────────────────
logger.info("[STARTUP] Adding CORS middleware — allows frontend (localhost:3000) to call this API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ──────────────────────────────────────────────────────────────
#  REQUEST LOGGING MIDDLEWARE
#  This runs before and after EVERY request. It logs what came
#  in and how long it took — essential for debugging.
# ──────────────────────────────────────────────────────────────
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    logger.info("")
    logger.info("━" * 60)
    logger.info(f"[REQUEST] \033[1m{request.method} {request.url.path}\033[0m")
    logger.info(f"[REQUEST] Coming from: {request.headers.get('origin', 'unknown origin')}")

    if request.query_params:
        logger.info(f"[REQUEST] Query params: {dict(request.query_params)}")

    response = await call_next(request)

    duration_ms = (time.time() - start) * 1000
    status_emoji = "✓" if response.status_code < 400 else "✗"
    logger.info(f"[RESPONSE] {status_emoji} Status {response.status_code} — took {duration_ms:.0f}ms")
    logger.info("━" * 60)
    return response


@app.get("/api/equipment", response_model=list[EquipmentRead])
def list_equipment(db: Session = Depends(get_db)):
    logger.info("[STEP 1/3] Querying all equipment from PostgreSQL")
    logger.info("[STEP 1/3] Using 'joinedload' to fetch readings + predictions in one query")
    logger.info("[STEP 1/3] (Without joinedload, SQLAlchemy would run a separate query for each equipment's readings — the 'N+1 problem')")

    equipment_list = (
        db.query(Equipment)
        .options(joinedload(Equipment.readings).joinedload(SensorReading.prediction))
        .all()
    )

    logger.info(f"[STEP 2/3] Found {len(equipment_list)} equipment items")

    results = []
    for eq in equipment_list:
        latest_reading = eq.readings[0] if eq.readings else None
        latest_prediction = (
            latest_reading.prediction if latest_reading else None
        )
        status = latest_prediction.status if latest_prediction else "no prediction"
        logger.info(f"  → {eq.name}: {len(eq.readings)} readings, status={status}")

        results.append(
            EquipmentRead(
                id=eq.id,
                name=eq.name,
                type=eq.type,
                location=eq.location,
                installed_date=eq.installed_date,
                created_at=eq.created_at,
                latest_reading=latest_reading,
                latest_prediction=latest_prediction,
            )
        )

    logger.info(f"[STEP 3/3] Serializing {len(results)} equipment items to JSON (Pydantic does this automatically via response_model)")
    return results


@app.post("/api/equipment", response_model=EquipmentRead, status_code=201)
def create_equipment(data: EquipmentCreate, db: Session = Depends(get_db)):
    logger.info(f"[STEP 1/3] Creating new equipment: name='{data.name}', type='{data.type}'")
    logger.info("[STEP 1/3] FastAPI already validated the request body against EquipmentCreate (Pydantic schema)")

    equipment = Equipment(
        name=data.name,
        type=data.type,
        location=data.location,
        installed_date=data.installed_date,
    )
    db.add(equipment)

    logger.info("[STEP 2/3] Calling db.commit() — this runs the INSERT SQL and saves to PostgreSQL")
    db.commit()
    db.refresh(equipment)

    logger.info(f"[STEP 3/3] Equipment created with id={equipment.id}")
    return EquipmentRead(
        id=equipment.id,
        name=equipment.name,
        type=equipment.type,
        location=equipment.location,
        installed_date=equipment.installed_date,
        created_at=equipment.created_at,
    )


@app.get("/api/equipment/{equipment_id}", response_model=EquipmentDetail)
def get_equipment(equipment_id: uuid.UUID, db: Session = Depends(get_db)):
    logger.info(f"[STEP 1/2] Looking up equipment {equipment_id}")
    logger.info("[STEP 1/2] Eager-loading all readings and their predictions with joinedload")

    equipment = (
        db.query(Equipment)
        .options(joinedload(Equipment.readings).joinedload(SensorReading.prediction))
        .filter(Equipment.id == equipment_id)
        .first()
    )

    if not equipment:
        logger.info(f"[STEP 2/2] Equipment not found — returning 404")
        raise HTTPException(status_code=404, detail="Equipment not found")

    readings_with_predictions = sum(1 for r in equipment.readings if r.prediction)
    logger.info(f"[STEP 2/2] Found '{equipment.name}' with {len(equipment.readings)} readings ({readings_with_predictions} have AI predictions)")
    return equipment


# ──────────────────────────────────────────────────────────────
#  CSV EXPORT
#  Downloads all readings for an equipment as a CSV file.
#  We use Python's built-in csv module + io.StringIO to build
#  the CSV in memory — no temp files needed.
#  The Content-Disposition header tells the browser to download
#  the response as a file instead of displaying it.
# ──────────────────────────────────────────────────────────────
@app.get("/api/equipment/{equipment_id}/export")
def export_equipment_csv(equipment_id: uuid.UUID, db: Session = Depends(get_db)):
    logger.info(f"[CSV EXPORT] Exporting readings for equipment {equipment_id}")

    equipment = (
        db.query(Equipment)
        .options(joinedload(Equipment.readings).joinedload(SensorReading.prediction))
        .filter(Equipment.id == equipment_id)
        .first()
    )

    if not equipment:
        raise HTTPException(status_code=404, detail="Equipment not found")

    logger.info(f"[CSV EXPORT] Found '{equipment.name}' with {len(equipment.readings)} readings")
    logger.info("[CSV EXPORT] Building CSV in memory using io.StringIO (no temp files)")

    output = io.StringIO()
    writer = csv.writer(output)

    # Write header row
    writer.writerow([
        "timestamp", "temperature_celsius", "vibration_mm_s", "pressure_psi",
        "operating_hours", "prediction_status", "confidence", "reasoning", "recommended_action",
    ])

    # Write data rows (newest first, same order as the UI)
    for reading in equipment.readings:
        pred = reading.prediction
        writer.writerow([
            reading.recorded_at.isoformat(),
            reading.temperature_celsius,
            reading.vibration_mm_s,
            reading.pressure_psi,
            reading.operating_hours,
            pred.status if pred else "",
            f"{pred.confidence:.2f}" if pred else "",
            pred.reasoning if pred else "",
            pred.recommended_action if pred else "",
        ])

    logger.info(f"[CSV EXPORT] CSV built — {len(equipment.readings)} data rows")
    logger.info("[CSV EXPORT] Returning with Content-Disposition: attachment → browser will download the file")

    csv_content = output.getvalue()
    safe_name = equipment.name.replace(" ", "_").lower()

    return StreamingResponse(
        iter([csv_content]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_readings.csv"'},
    )


@app.post("/api/readings", response_model=SensorReadingRead, status_code=201)
async def submit_reading(data: SensorReadingCreate, db: Session = Depends(get_db)):
    logger.info("[STEP 1/6] ── SUBMIT READING — this is the core workflow ──")
    logger.info(f"[STEP 1/6] Received sensor data: temp={data.temperature_celsius}°C, vibration={data.vibration_mm_s}mm/s, pressure={data.pressure_psi}PSI, hours={data.operating_hours}")
    logger.info("[STEP 1/6] Pydantic already validated: temp is between -50 and 500, vibration >= 0, etc.")

    # Verify equipment exists
    equipment = db.query(Equipment).filter(Equipment.id == data.equipment_id).first()
    if not equipment:
        logger.info("[ERROR] Equipment not found — returning 404")
        raise HTTPException(status_code=404, detail="Equipment not found")

    logger.info(f"[STEP 2/6] Equipment verified: '{equipment.name}' ({equipment.type})")

    # Save reading
    logger.info("[STEP 3/6] Saving sensor reading to PostgreSQL (INSERT INTO sensor_readings ...)")
    reading = SensorReading(
        equipment_id=data.equipment_id,
        temperature_celsius=data.temperature_celsius,
        vibration_mm_s=data.vibration_mm_s,
        pressure_psi=data.pressure_psi,
        operating_hours=data.operating_hours,
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)
    logger.info(f"[STEP 3/6] Reading saved with id={reading.id}")

    # Fetch recent readings for context
    logger.info("[STEP 4/6] Fetching last 5 readings to give the AI context (like a doctor reviewing patient history)")
    recent = (
        db.query(SensorReading)
        .filter(SensorReading.equipment_id == data.equipment_id)
        .filter(SensorReading.id != reading.id)
        .order_by(SensorReading.recorded_at.desc())
        .limit(5)
        .all()
    )
    recent_dicts = [
        {
            "temperature_celsius": r.temperature_celsius,
            "vibration_mm_s": r.vibration_mm_s,
            "pressure_psi": r.pressure_psi,
            "operating_hours": r.operating_hours,
        }
        for r in recent
    ]
    logger.info(f"[STEP 4/6] Found {len(recent)} previous readings for context")

    # AI analysis
    logger.info("[STEP 5/6] Sending data to Ollama (llama3.2) for AI analysis...")
    logger.info("[STEP 5/6] This is an HTTP POST to localhost:11434 — Ollama runs the LLM locally on your machine")
    analysis = await analyze_reading(
        equipment_type=equipment.type,
        temperature_celsius=data.temperature_celsius,
        vibration_mm_s=data.vibration_mm_s,
        pressure_psi=data.pressure_psi,
        operating_hours=data.operating_hours,
        recent_readings=recent_dicts,
    )
    logger.info(f"[STEP 5/6] AI result: status={analysis['status']}, confidence={analysis['confidence']:.0%}")
    logger.info(f"[STEP 5/6] AI reasoning: {analysis['reasoning']}")

    # Save prediction
    logger.info("[STEP 6/6] Saving AI prediction to PostgreSQL (INSERT INTO predictions ...)")
    prediction = Prediction(
        reading_id=reading.id,
        status=analysis["status"],
        confidence=analysis["confidence"],
        reasoning=analysis["reasoning"],
        recommended_action=analysis["recommended_action"],
    )
    db.add(prediction)
    db.commit()
    db.refresh(prediction)
    db.refresh(reading)
    logger.info(f"[STEP 6/6] Prediction saved — returning reading + prediction as JSON to the frontend")

    # ── Email notification for critical readings ──
    # If the AI flags equipment as critical, simulate an email alert.
    # In production this would be an async task (Celery/SQS) so the
    # API response isn't slowed down by email sending.
    notification = None
    if analysis["status"] == "critical":
        logger.info("[NOTIFICATION] Status is CRITICAL — triggering email alert simulation")
        notification = simulate_email_alert(
            equipment_name=equipment.name,
            status=analysis["status"],
            confidence=analysis["confidence"],
            reasoning=analysis["reasoning"],
            recommended_action=analysis["recommended_action"],
            temperature=data.temperature_celsius,
            vibration=data.vibration_mm_s,
            pressure=data.pressure_psi,
        )

    # ── WebSocket broadcast ──
    # Notify all connected browser tabs that a new reading arrived.
    # This is how the dashboard and other equipment pages update in real time.
    broadcast_payload: dict = {
        "type": "new_reading",
        "equipment_id": str(data.equipment_id),
        "reading": {
            "id": str(reading.id),
            "temperature_celsius": reading.temperature_celsius,
            "vibration_mm_s": reading.vibration_mm_s,
            "pressure_psi": reading.pressure_psi,
            "operating_hours": reading.operating_hours,
            "recorded_at": reading.recorded_at.isoformat(),
        },
        "prediction": {
            "status": analysis["status"],
            "confidence": analysis["confidence"],
            "reasoning": analysis["reasoning"],
            "recommended_action": analysis["recommended_action"],
        },
    }
    if notification:
        broadcast_payload["notification"] = notification
    await ws_manager.broadcast(broadcast_payload)

    return reading


# ──────────────────────────────────────────────────────────────
#  STREAMING AI RESPONSE (Server-Sent Events)
#  This endpoint does the same thing as POST /api/readings, but
#  streams the AI response token-by-token using SSE (Server-Sent
#  Events). The browser receives text as it's generated — like
#  watching ChatGPT type.
#
#  SSE format: each event is "data: {json}\n\n"
#  The browser reads these with a ReadableStream reader.
#  Unlike WebSockets, SSE is one-directional (server → client)
#  and works over regular HTTP — simpler for this use case.
# ──────────────────────────────────────────────────────────────
@app.post("/api/readings/stream")
async def submit_reading_stream(data: SensorReadingCreate, db: Session = Depends(get_db)):
    logger.info("[STREAM] ── Streaming reading submission ──")

    # Verify equipment exists
    equipment = db.query(Equipment).filter(Equipment.id == data.equipment_id).first()
    if not equipment:
        raise HTTPException(status_code=404, detail="Equipment not found")

    # Save reading first (same as non-streaming)
    reading = SensorReading(
        equipment_id=data.equipment_id,
        temperature_celsius=data.temperature_celsius,
        vibration_mm_s=data.vibration_mm_s,
        pressure_psi=data.pressure_psi,
        operating_hours=data.operating_hours,
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)
    logger.info(f"[STREAM] Reading saved with id={reading.id}")

    # Fetch recent readings for context
    recent = (
        db.query(SensorReading)
        .filter(SensorReading.equipment_id == data.equipment_id)
        .filter(SensorReading.id != reading.id)
        .order_by(SensorReading.recorded_at.desc())
        .limit(5)
        .all()
    )
    recent_dicts = [
        {
            "temperature_celsius": r.temperature_celsius,
            "vibration_mm_s": r.vibration_mm_s,
            "pressure_psi": r.pressure_psi,
            "operating_hours": r.operating_hours,
        }
        for r in recent
    ]

    async def generate_sse():
        """Async generator that yields SSE-formatted events."""
        analysis = None

        async for chunk in analyze_reading_stream(
            equipment_type=equipment.type,
            temperature_celsius=data.temperature_celsius,
            vibration_mm_s=data.vibration_mm_s,
            pressure_psi=data.pressure_psi,
            operating_hours=data.operating_hours,
            recent_readings=recent_dicts,
        ):
            if isinstance(chunk, dict) and chunk.get("done"):
                # Final chunk — save prediction and broadcast
                analysis = chunk["analysis"]

                prediction = Prediction(
                    reading_id=reading.id,
                    status=analysis["status"],
                    confidence=analysis["confidence"],
                    reasoning=analysis["reasoning"],
                    recommended_action=analysis["recommended_action"],
                )
                db.add(prediction)
                db.commit()
                db.refresh(prediction)
                logger.info(f"[STREAM] Prediction saved: {analysis['status']}")

                # Email notification for critical
                notification = None
                if analysis["status"] == "critical":
                    notification = simulate_email_alert(
                        equipment_name=equipment.name,
                        status=analysis["status"],
                        confidence=analysis["confidence"],
                        reasoning=analysis["reasoning"],
                        recommended_action=analysis["recommended_action"],
                        temperature=data.temperature_celsius,
                        vibration=data.vibration_mm_s,
                        pressure=data.pressure_psi,
                    )

                # WebSocket broadcast
                broadcast_payload: dict = {
                    "type": "new_reading",
                    "equipment_id": str(data.equipment_id),
                    "reading": {
                        "id": str(reading.id),
                        "temperature_celsius": reading.temperature_celsius,
                        "vibration_mm_s": reading.vibration_mm_s,
                        "pressure_psi": reading.pressure_psi,
                        "operating_hours": reading.operating_hours,
                        "recorded_at": reading.recorded_at.isoformat(),
                    },
                    "prediction": analysis,
                }
                if notification:
                    broadcast_payload["notification"] = notification
                await ws_manager.broadcast(broadcast_payload)

                # Send done event to the client
                yield f"data: {json.dumps({'type': 'done', 'prediction': analysis})}\n\n"
            else:
                # Token chunk — forward to client
                yield f"data: {json.dumps({'type': 'token', 'token': chunk})}\n\n"

    return StreamingResponse(
        generate_sse(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/readings", response_model=list[SensorReadingRead])
def list_readings(
    equipment_id: uuid.UUID,
    limit: int = Query(default=20, le=100),
    db: Session = Depends(get_db),
):
    logger.info(f"[QUERY] Fetching last {limit} readings for equipment {equipment_id}")
    logger.info("[QUERY] Using joinedload to include predictions in the same query")

    readings = (
        db.query(SensorReading)
        .options(joinedload(SensorReading.prediction))
        .filter(SensorReading.equipment_id == equipment_id)
        .order_by(SensorReading.recorded_at.desc())
        .limit(limit)
        .all()
    )

    logger.info(f"[QUERY] Returning {len(readings)} readings")
    return readings


# ──────────────────────────────────────────────────────────────
#  WEBSOCKET ENDPOINT
#  The browser opens a persistent connection to /ws.
#  Unlike HTTP (request → response → done), a WebSocket stays
#  open so the server can push messages to the client at any time.
#  We use this to notify all browser tabs when a new reading
#  is submitted — no polling needed.
# ──────────────────────────────────────────────────────────────
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            # Keep the connection alive by waiting for messages
            # (the client doesn't send anything, but we need to
            # keep the receive loop running to detect disconnects)
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
        logger.info("[WEBSOCKET] Client cleanly disconnected")
