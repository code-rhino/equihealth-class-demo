"use client";

import { useState } from "react";
import type { EquipmentRead, SensorReadingCreate } from "@/lib/api";
import { submitReading, submitReadingStream } from "@/lib/api";

interface ReadingFormProps {
  equipmentId?: string;
  equipmentList?: EquipmentRead[];
  onSuccess?: () => void;
}

export default function ReadingForm({
  equipmentId,
  equipmentList,
  onSuccess,
}: ReadingFormProps) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedEquipment, setSelectedEquipment] = useState(
    equipmentId || ""
  );
  const [useStreaming, setUseStreaming] = useState(false);
  const [streamingText, setStreamingText] = useState("");

  // This log runs every time React re-renders this component
  console.log("[REACT] ReadingForm rendered. loading =", loading, "— React re-renders whenever state changes (useState)");

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");

    console.log("[REACT] ── Form Submitted ──");
    console.log("[REACT] e.preventDefault() stops the browser from doing a full page reload");
    console.log("[REACT] (Without it, the browser would POST the form data and navigate away)");

    const form = new FormData(e.currentTarget);
    const data: SensorReadingCreate = {
      equipment_id: selectedEquipment || (form.get("equipment_id") as string),
      temperature_celsius: parseFloat(form.get("temperature_celsius") as string),
      vibration_mm_s: parseFloat(form.get("vibration_mm_s") as string),
      pressure_psi: parseFloat(form.get("pressure_psi") as string),
      operating_hours: parseFloat(form.get("operating_hours") as string),
    };

    console.log("[REACT] Parsed form data:", data);
    console.log("[REACT] Setting loading=true → React will re-render and show the spinner");
    setLoading(true);
    setStreamingText("");

    try {
      if (useStreaming) {
        // ── Streaming path ──
        // Tokens arrive one at a time and we append them to streamingText.
        // The user sees the AI "typing" its response in real time.
        console.log("[REACT] Using streaming mode — tokens will appear word by word");
        await submitReadingStream(
          data,
          (token) => {
            setStreamingText((prev) => prev + token);
          },
          () => {
            console.log("[REACT] Stream complete — calling onSuccess()");
            onSuccess?.();
          }
        );
      } else {
        // ── Regular path (unchanged) ──
        console.log("[REACT] Calling submitReading() → this sends a POST request to FastAPI");
        console.log("[REACT] The 'await' keyword pauses here until the server responds");
        console.log("[REACT] (The spinner keeps spinning because React already re-rendered)");

        await submitReading(data);

        console.log("[REACT] ✓ API call succeeded!");
        console.log("[REACT] Calling onSuccess() → this triggers router.refresh()");
        console.log("[REACT] router.refresh() tells Next.js to re-fetch the server component data");
        console.log("[REACT] (The page will re-render with the new reading, without a full page reload)");
        onSuccess?.();
      }

      (e.target as HTMLFormElement).reset();
      if (!equipmentId) setSelectedEquipment("");
    } catch {
      console.log("[REACT] ✗ API call failed — showing error message to user");
      setError("Failed to submit reading. Please try again.");
    } finally {
      console.log("[REACT] Setting loading=false → spinner disappears on next render");
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {!equipmentId && equipmentList && (
        <div>
          <label className="mb-1 block text-sm font-medium text-text-secondary">
            Equipment
          </label>
          <select
            name="equipment_id"
            required
            value={selectedEquipment}
            onChange={(e) => setSelectedEquipment(e.target.value)}
            className="w-full rounded-lg border border-border bg-bg-input px-3 py-2 text-text-primary focus:border-accent focus:outline-none"
          >
            <option value="">Select equipment...</option>
            {equipmentList.map((eq) => (
              <option key={eq.id} value={eq.id}>
                {eq.name}
              </option>
            ))}
          </select>
        </div>
      )}

      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="mb-1 block text-sm font-medium text-text-secondary">
            Temperature (°C)
          </label>
          <input
            type="number"
            name="temperature_celsius"
            step="0.1"
            required
            placeholder="e.g. 65.0"
            className="w-full rounded-lg border border-border bg-bg-input px-3 py-2 font-mono text-text-primary focus:border-accent focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-text-secondary">
            Vibration (mm/s)
          </label>
          <input
            type="number"
            name="vibration_mm_s"
            step="0.1"
            min="0"
            required
            placeholder="e.g. 3.5"
            className="w-full rounded-lg border border-border bg-bg-input px-3 py-2 font-mono text-text-primary focus:border-accent focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-text-secondary">
            Pressure (PSI)
          </label>
          <input
            type="number"
            name="pressure_psi"
            step="0.1"
            min="0"
            required
            placeholder="e.g. 150.0"
            className="w-full rounded-lg border border-border bg-bg-input px-3 py-2 font-mono text-text-primary focus:border-accent focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-text-secondary">
            Operating Hours
          </label>
          <input
            type="number"
            name="operating_hours"
            step="1"
            min="0"
            required
            placeholder="e.g. 4800"
            className="w-full rounded-lg border border-border bg-bg-input px-3 py-2 font-mono text-text-primary focus:border-accent focus:outline-none"
          />
        </div>
      </div>

      {/* ── Streaming toggle ── */}
      <label className="flex items-center gap-2 text-sm text-text-secondary">
        <input
          type="checkbox"
          checked={useStreaming}
          onChange={(e) => setUseStreaming(e.target.checked)}
          className="rounded border-border"
        />
        Stream AI response (watch the AI think in real time)
      </label>

      {error && (
        <p className="text-sm text-status-critical">{error}</p>
      )}

      <button
        type="submit"
        disabled={loading}
        className="w-full rounded-lg bg-accent px-4 py-2.5 font-medium text-white transition-colors hover:bg-accent/80 disabled:opacity-50"
      >
        {loading ? (
          <span className="flex items-center justify-center gap-2">
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white" />
            {useStreaming ? "Streaming AI response..." : "Analyzing with AI..."}
          </span>
        ) : (
          "Submit Reading"
        )}
      </button>

      {/* ── Streaming text display ── */}
      {streamingText && (
        <div className="rounded-lg border border-border bg-bg-primary p-3 font-mono text-sm text-text-primary">
          <div className="mb-1 text-xs text-text-secondary">AI Response (streaming):</div>
          <div className="whitespace-pre-wrap">
            {streamingText}
            {loading && (
              <span className="inline-block h-4 w-1.5 animate-pulse bg-accent" />
            )}
          </div>
        </div>
      )}
    </form>
  );
}
