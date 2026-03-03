import type { SensorReadingRead } from "@/lib/api";

interface ReadingsChartProps {
  readings: SensorReadingRead[];
}

function BarChart({
  label,
  values,
  maxVal,
  color,
}: {
  label: string;
  values: { val: number; date: string }[];
  maxVal: number;
  color: string;
}) {
  return (
    <div>
      <div className="mb-2 flex items-center justify-between text-xs">
        <span className="font-medium text-text-secondary">{label}</span>
        <span className="text-text-secondary">
          max: {maxVal.toFixed(1)}
        </span>
      </div>
      <div className="flex items-end gap-1" style={{ height: "80px" }}>
        {values.map((v, i) => {
          const pct = maxVal > 0 ? (v.val / maxVal) * 100 : 0;
          return (
            <div
              key={i}
              className="group relative flex-1"
              style={{ height: "100%" }}
            >
              <div
                className="absolute bottom-0 w-full rounded-t-sm transition-all"
                style={{
                  height: `${Math.max(pct, 2)}%`,
                  backgroundColor: color,
                  opacity: 0.7 + (i / values.length) * 0.3,
                }}
              />
              <div className="pointer-events-none absolute -top-6 left-1/2 -translate-x-1/2 whitespace-nowrap rounded bg-bg-primary px-1.5 py-0.5 text-xs text-text-primary opacity-0 shadow-lg transition-opacity group-hover:opacity-100">
                {v.val.toFixed(1)}
              </div>
            </div>
          );
        })}
      </div>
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

  // Show chronological order (oldest first)
  const sorted = [...readings].reverse();

  const temps = sorted.map((r) => ({
    val: r.temperature_celsius,
    date: r.recorded_at,
  }));
  const vibs = sorted.map((r) => ({
    val: r.vibration_mm_s,
    date: r.recorded_at,
  }));
  const pressures = sorted.map((r) => ({
    val: r.pressure_psi,
    date: r.recorded_at,
  }));

  const maxTemp = Math.max(...temps.map((t) => t.val), 100);
  const maxVib = Math.max(...vibs.map((v) => v.val), 10);
  const maxPressure = Math.max(...pressures.map((p) => p.val), 100);

  return (
    <div className="space-y-5 rounded-lg border border-border bg-bg-card p-4">
      <h3 className="text-sm font-semibold text-text-primary">
        Sensor Trends
      </h3>
      <BarChart
        label="Temperature (°C)"
        values={temps}
        maxVal={maxTemp}
        color="#ef4444"
      />
      <BarChart
        label="Vibration (mm/s)"
        values={vibs}
        maxVal={maxVib}
        color="#eab308"
      />
      <BarChart
        label="Pressure (PSI)"
        values={pressures}
        maxVal={maxPressure}
        color="#3b82f6"
      />
    </div>
  );
}
