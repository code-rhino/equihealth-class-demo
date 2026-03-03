const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// ──────────────────────────────────────────────────────────────
//  LOGGING HELPER
//  console.log in Next.js shows up in two places:
//  - Server Components → your TERMINAL (where you ran npm run dev)
//  - Client Components ("use client") → your BROWSER dev tools (F12)
//  This helps you understand which code runs where.
// ──────────────────────────────────────────────────────────────
function log(location: "server" | "client", ...args: unknown[]) {
  const prefix =
    location === "server"
      ? "[NEXT.JS SERVER]"
      : "[NEXT.JS CLIENT]";
  console.log(prefix, ...args);
}

// Detect if we're running on the server or in the browser
const isServer = typeof window === "undefined";
const side = isServer ? "server" : "client";

// --- Types ---

export interface PredictionRead {
  id: string;
  reading_id: string;
  status: "healthy" | "warning" | "critical";
  confidence: number;
  reasoning: string;
  recommended_action: string;
  predicted_at: string;
}

export interface SensorReadingRead {
  id: string;
  equipment_id: string;
  temperature_celsius: number;
  vibration_mm_s: number;
  pressure_psi: number;
  operating_hours: number;
  recorded_at: string;
  prediction: PredictionRead | null;
}

export interface EquipmentRead {
  id: string;
  name: string;
  type: string;
  location: string;
  installed_date: string;
  created_at: string;
  latest_reading: SensorReadingRead | null;
  latest_prediction: PredictionRead | null;
}

export interface EquipmentDetail {
  id: string;
  name: string;
  type: string;
  location: string;
  installed_date: string;
  created_at: string;
  readings: SensorReadingRead[];
}

export interface SensorReadingCreate {
  equipment_id: string;
  temperature_celsius: number;
  vibration_mm_s: number;
  pressure_psi: number;
  operating_hours: number;
}

// --- API Functions ---

export async function fetchEquipment(): Promise<EquipmentRead[]> {
  log(side, "── fetchEquipment() called ──");
  log(side, `Fetching GET ${API_URL}/api/equipment`);
  log(side, "cache: 'no-store' tells Next.js to always fetch fresh data (no caching)");

  const start = performance.now();
  const res = await fetch(`${API_URL}/api/equipment`, { cache: "no-store" });

  if (!res.ok) {
    log(side, `✗ Request failed with status ${res.status}`);
    throw new Error("Failed to fetch equipment");
  }

  const data = await res.json();
  const duration = (performance.now() - start).toFixed(0);
  log(side, `✓ Received ${data.length} equipment items in ${duration}ms`);

  for (const eq of data) {
    const status = eq.latest_prediction?.status || "no prediction yet";
    log(side, `  → ${eq.name}: ${status}`);
  }

  return data;
}

export async function fetchEquipmentDetail(
  id: string
): Promise<EquipmentDetail> {
  log(side, "── fetchEquipmentDetail() called ──");
  log(side, `Fetching GET ${API_URL}/api/equipment/${id}`);

  const start = performance.now();
  const res = await fetch(`${API_URL}/api/equipment/${id}`, {
    cache: "no-store",
  });

  if (!res.ok) {
    log(side, `✗ Request failed with status ${res.status}`);
    throw new Error("Failed to fetch equipment detail");
  }

  const data = await res.json();
  const duration = (performance.now() - start).toFixed(0);
  log(side, `✓ Loaded '${data.name}' with ${data.readings.length} readings in ${duration}ms`);

  return data;
}

export async function submitReading(
  data: SensorReadingCreate
): Promise<SensorReadingRead> {
  // This runs in the browser (called from a "use client" component)
  log("client", "── submitReading() called ──");
  log("client", "This is the most important API call — it triggers the full AI pipeline:");
  log("client", "  1. Browser sends POST to FastAPI with sensor data");
  log("client", "  2. FastAPI saves reading to PostgreSQL");
  log("client", "  3. FastAPI sends data to Ollama for AI analysis");
  log("client", "  4. FastAPI saves AI prediction to PostgreSQL");
  log("client", "  5. FastAPI returns reading + prediction as JSON");
  log("client", "  6. Browser receives response and React re-renders");
  log("client", `POST ${API_URL}/api/readings`);
  log("client", "Request body:", JSON.stringify(data, null, 2));

  const start = performance.now();
  const res = await fetch(`${API_URL}/api/readings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });

  if (!res.ok) {
    log("client", `✗ Request failed with status ${res.status}`);
    throw new Error("Failed to submit reading");
  }

  const result = await res.json();
  const duration = (performance.now() - start).toFixed(0);
  log("client", `✓ Response received in ${duration}ms`);
  log("client", `  AI prediction: ${result.prediction?.status} (${((result.prediction?.confidence || 0) * 100).toFixed(0)}% confidence)`);
  log("client", `  Reasoning: ${result.prediction?.reasoning}`);

  return result;
}

// ──────────────────────────────────────────────────────────────
//  STREAMING AI RESPONSE
//  This function sends a reading to the streaming endpoint and
//  processes Server-Sent Events (SSE) as they arrive.
//
//  SSE is a simple protocol: the server sends lines like
//  "data: {json}\n\n" and we read them one at a time.
//
//  We use the browser's built-in ReadableStream API to read
//  the response chunk by chunk — no special library needed.
// ──────────────────────────────────────────────────────────────
export async function submitReadingStream(
  data: SensorReadingCreate,
  onToken: (token: string) => void,
  onDone: (prediction: PredictionRead) => void
): Promise<void> {
  log("client", "── submitReadingStream() called ──");
  log("client", "Using SSE (Server-Sent Events) to stream AI response token by token");
  log("client", `POST ${API_URL}/api/readings/stream`);

  const res = await fetch(`${API_URL}/api/readings/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });

  if (!res.ok) {
    log("client", `✗ Stream request failed with status ${res.status}`);
    throw new Error("Failed to start streaming");
  }

  const reader = res.body?.getReader();
  if (!reader) throw new Error("No response body");

  const decoder = new TextDecoder();
  let buffer = "";

  log("client", "Reading SSE stream — tokens will arrive one at a time");

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    // SSE events are separated by double newlines
    const events = buffer.split("\n\n");
    buffer = events.pop() || ""; // Keep incomplete event in buffer

    for (const event of events) {
      const line = event.trim();
      if (!line.startsWith("data: ")) continue;

      const jsonStr = line.slice(6); // Remove "data: " prefix
      try {
        const parsed = JSON.parse(jsonStr);
        if (parsed.type === "token") {
          onToken(parsed.token);
        } else if (parsed.type === "done") {
          log("client", "✓ Stream complete — prediction received");
          log("client", `  Status: ${parsed.prediction.status}`);
          onDone(parsed.prediction);
        }
      } catch {
        log("client", "Failed to parse SSE event:", jsonStr);
      }
    }
  }
}

export async function fetchReadings(
  equipmentId: string,
  limit = 20
): Promise<SensorReadingRead[]> {
  log(side, `── fetchReadings() called (limit=${limit}) ──`);
  log(side, `Fetching GET ${API_URL}/api/readings?equipment_id=${equipmentId}&limit=${limit}`);

  const res = await fetch(
    `${API_URL}/api/readings?equipment_id=${equipmentId}&limit=${limit}`,
    { cache: "no-store" }
  );

  if (!res.ok) {
    log(side, `✗ Request failed with status ${res.status}`);
    throw new Error("Failed to fetch readings");
  }

  const data = await res.json();
  log(side, `✓ Received ${data.length} readings`);
  return data;
}
