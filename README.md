# EquiHealth - Equipment Health Monitor

A factory floor manager enters sensor readings from machines; an AI model running on your laptop analyzes the data and predicts whether equipment needs maintenance. This is a full-stack app that ties together four technologies you'll encounter in industry.

## What You're Building With

| Technology | What It Does | In This Project |
|------------|-------------|-----------------|
| **Next.js** | React framework for building web UIs | The dashboard you see in the browser (frontend) |
| **FastAPI** | Python framework for building APIs | Receives sensor data, talks to the database and AI (backend) |
| **PostgreSQL** | Relational database | Stores equipment info, sensor readings, and AI predictions |
| **Ollama** | Runs AI models locally on your machine | Analyzes sensor readings and predicts maintenance needs |

### How they connect

```
You (browser @ localhost:3000)
 |
 |  clicks, form submissions
 v
Next.js frontend  ──  renders pages, sends/receives JSON
 |
 |  HTTP requests (fetch)
 v
FastAPI backend (localhost:8000)  ──  Python API that handles business logic
 |                    |
 |  SQL queries       |  HTTP POST with sensor data
 v                    v
PostgreSQL           Ollama (localhost:11434)
(localhost:5432)     runs llama3.2 (~1B parameter LLM)
stores all data      returns JSON: status, confidence,
                     reasoning, recommended action
```

---

## Prerequisites (Install These First)

### 1. Python 3.12+

You probably have this already. Check with:

```bash
python3 --version
```

### 2. Node.js 20+

Needed to run the Next.js frontend. Check with:

```bash
node --version
```

If you don't have it: https://nodejs.org (download the LTS version)

### 3. Docker Desktop

Docker lets us run PostgreSQL in a container so you don't have to install a database directly on your machine. Think of it as a lightweight virtual machine.

- Download: https://www.docker.com/products/docker-desktop
- Install it and **make sure Docker Desktop is running** (you should see the whale icon in your menu bar/taskbar)

Verify it's working:

```bash
docker --version
```

### 4. Ollama

Ollama lets you run AI language models locally (no API key needed, no cloud, everything stays on your laptop).

- Download: https://ollama.com
- Install and run it

Verify it's working:

```bash
ollama --version
```

---

## Setup (Step by Step)

Run all commands from the project root (`equihealth/`) unless noted otherwise.

### Step 1: Download the AI Model

This downloads llama3.2 (~2GB). It only needs to happen once.

```bash
ollama pull llama3.2
```

You can verify it downloaded:

```bash
ollama list
```

You should see `llama3.2` in the output.

### Step 2: Start the Database

This starts PostgreSQL inside a Docker container. The `-d` flag means "run in the background."

```bash
docker compose up -d
```

Check that it's running and healthy:

```bash
docker compose ps
```

You should see `equihealth-db` with status `Up` and `(healthy)`.

**What just happened?** Docker read `docker-compose.yml`, downloaded a PostgreSQL image, and started it. The database is now accessible at `localhost:5432` with username `monitor`, password `monitor123`, and database name `equipment_health`. You didn't have to install PostgreSQL on your machine.

### Step 3: Install Python Dependencies

```bash
pip install -r backend/requirements.txt
```

### Step 4: Start the Backend

```bash
uvicorn backend.main:app --reload --port 8000
```

- `uvicorn` is the server that runs your FastAPI app
- `--reload` means it auto-restarts when you edit Python files (great for development)
- `--port 8000` tells it to listen on port 8000

**Leave this terminal running.** Open a new terminal for the next steps.

You can check it's working by visiting http://localhost:8000/docs in your browser. This is **Swagger UI** - FastAPI auto-generates interactive API documentation from your code. You can even test API calls right from this page.

### Step 5: Seed Sample Data

In a new terminal:

```bash
python3 -m backend.seed
```

This creates 3 pieces of factory equipment with sensor reading history and runs each through the AI for an initial prediction. You should see output like:

```
Seeding database...
Generating AI predictions for latest readings...
  CNC Milling Machine: warning (85%)
  Hydraulic Press: warning (60%)
  Electric Motor: healthy (90%)
Seeded: 3 equipment, 15 readings, 3 predictions
```

### Step 6: Start the Frontend

```bash
cd frontend
npm install
npm run dev
```

- `npm install` downloads JavaScript dependencies (only needed the first time)
- `npm run dev` starts the Next.js dev server with hot reload

Open http://localhost:3000 in your browser. You should see the dashboard with 3 equipment cards.

---

## Using the App

### Dashboard (localhost:3000)

Shows all equipment as cards. Each card displays:
- Equipment name and type
- Latest sensor values
- AI health prediction badge (green = healthy, yellow = warning, red = critical)

### Equipment Detail Page

Click any equipment card. You'll see:
- **Submit New Reading** form - enter sensor values and click Submit
- **Sensor Trends** - bar charts showing how readings have changed over time
- **Reading History** - every reading with its AI prediction, reasoning, and recommended action

### Try These Sample Readings

**Healthy hydraulic press:**

| Field | Value |
|-------|-------|
| Temperature | 44 |
| Vibration | 1.5 |
| Pressure | 2200 |
| Operating Hours | 8850 |

**Overheating CNC machine (should trigger critical):**

| Field | Value |
|-------|-------|
| Temperature | 105 |
| Vibration | 15.2 |
| Pressure | 160 |
| Operating Hours | 5100 |

Watch the AI reasoning change as you submit readings with worsening values.

---

## How the Key Pieces Work

### FastAPI (backend/main.py)

FastAPI uses Python **decorators** to turn functions into API endpoints:

```python
@app.get("/api/equipment")        # GET request to this URL...
def list_equipment(db = ...):     # ...runs this function
    return db.query(Equipment)    # ...and returns JSON
```

The `POST /api/readings` endpoint is the most interesting - it saves the reading, sends it to Ollama for AI analysis, saves the prediction, and returns everything to the frontend.

### SQLAlchemy (backend/models.py)

Instead of writing raw SQL, we define Python classes that map to database tables:

```python
class Equipment(Base):
    __tablename__ = "equipment"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
```

SQLAlchemy translates operations on these classes into SQL queries automatically.

### Ollama Integration (backend/ollama_client.py)

We send a prompt to the local LLM with sensor data and ask it to respond in JSON format. If Ollama is down, a rule-based fallback kicks in so the demo never breaks.

### Next.js (frontend/)

- **Server Components** (default) run on the server and fetch data before sending HTML to the browser
- **Client Components** (`"use client"`) run in the browser and handle interactivity (like the form)
- The `lib/api.ts` file has TypeScript functions that call our FastAPI endpoints using `fetch()`

---

## Troubleshooting

**"Connection refused" on port 5432**
Docker Desktop isn't running, or the container isn't up. Start Docker Desktop, then run `docker compose up -d`.

**"Connection refused" on port 8000**
The backend isn't running. Run `uvicorn backend.main:app --reload --port 8000`.

**"ModuleNotFoundError: No module named 'psycopg2'"**
Run `pip install -r backend/requirements.txt` to install Python dependencies.

**AI predictions say "(Rule-based fallback)"**
Ollama isn't running or the model isn't downloaded. Run `ollama serve` (if not running) and `ollama pull llama3.2`.

**Frontend shows a fetch error**
Make sure the backend is running on port 8000 before starting the frontend.

---

## Stopping Everything

```bash
# Stop the frontend: Ctrl+C in that terminal
# Stop the backend: Ctrl+C in that terminal
# Stop the database:
docker compose down
```

Add `-v` to also delete the database data: `docker compose down -v`

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /api/equipment | List all equipment with latest status |
| POST | /api/equipment | Create new equipment |
| GET | /api/equipment/{id} | Equipment detail with full reading history |
| POST | /api/readings | Submit reading + trigger AI analysis |
| GET | /api/readings?equipment_id={uuid} | Recent readings for equipment |

Interactive API docs: http://localhost:8000/docs
