"use client";

// ──────────────────────────────────────────────────────────────
//  RECHARTS LINE CHARTS
//  We use three separate LineChart components — one per metric.
//  Why not one chart? Because pressure (2000+ PSI) would flatten
//  temperature (20-90°C) and vibration (0-12 mm/s) if they
//  shared a Y-axis. Separate charts keep each metric readable.
//
//  "use client" is required because Recharts uses browser APIs
//  (SVG rendering, mouse events for tooltips). Server Components
//  can't do that — they only produce static HTML on the server.
// ──────────────────────────────────────────────────────────────

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import type { SensorReadingRead } from "@/lib/api";

interface ReadingsChartProps {
  readings: SensorReadingRead[];
}

// Format timestamp to a short readable string for X-axis labels
function formatTime(dateStr: string): string {
  const d = new Date(dateStr);
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

// One chart block for a single metric
function MetricChart({
  label,
  dataKey,
  color,
  data,
  unit,
}: {
  label: string;
  dataKey: string;
  color: string;
  data: Record<string, unknown>[];
  unit: string;
}) {
  return (
    <div>
      <div className="mb-1 text-xs font-medium text-text-secondary">
        {label}
      </div>
      <ResponsiveContainer width="100%" height={100}>
        <LineChart data={data}>
          <XAxis
            dataKey="time"
            tick={{ fontSize: 10, fill: "#8b95a5" }}
            axisLine={{ stroke: "#2a3348" }}
            tickLine={false}
          />
          <YAxis
            tick={{ fontSize: 10, fill: "#8b95a5" }}
            axisLine={false}
            tickLine={false}
            width={45}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "#1e2538",
              border: "1px solid #2a3348",
              borderRadius: "8px",
              fontSize: "12px",
              color: "#e1e5eb",
            }}
            formatter={(value: number) => [`${value.toFixed(1)} ${unit}`, label]}
            labelFormatter={(label: string) => `Time: ${label}`}
          />
          <Line
            type="monotone"
            dataKey={dataKey}
            stroke={color}
            strokeWidth={2}
            dot={{ r: 3, fill: color }}
            activeDot={{ r: 5, fill: color }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default function ReadingsChart({ readings }: ReadingsChartProps) {
  if (readings.length === 0) {
    return (
      <p className="text-sm text-text-secondary">
        No readings to chart yet.
      </p>
    );
  }

  // Reverse to chronological order (oldest left → newest right)
  // The API returns newest first, but charts read left-to-right
  const data = [...readings].reverse().map((r) => ({
    time: formatTime(r.recorded_at),
    temperature: r.temperature_celsius,
    vibration: r.vibration_mm_s,
    pressure: r.pressure_psi,
  }));

  console.log("[REACT] ReadingsChart rendering with Recharts");
  console.log(`[REACT] ${data.length} data points, reversed to chronological order`);

  return (
    <div className="space-y-4 rounded-lg border border-border bg-bg-card p-4">
      <h3 className="text-sm font-semibold text-text-primary">
        Sensor Trends
      </h3>
      <MetricChart
        label="Temperature (°C)"
        dataKey="temperature"
        color="#ef4444"
        data={data}
        unit="°C"
      />
      <MetricChart
        label="Vibration (mm/s)"
        dataKey="vibration"
        color="#eab308"
        data={data}
        unit="mm/s"
      />
      <MetricChart
        label="Pressure (PSI)"
        dataKey="pressure"
        color="#3b82f6"
        data={data}
        unit="PSI"
      />
    </div>
  );
}
