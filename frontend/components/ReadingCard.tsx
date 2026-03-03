import type { SensorReadingRead } from "@/lib/api";
import PredictionBadge from "./PredictionBadge";

interface ReadingCardProps {
  reading: SensorReadingRead;
}

export default function ReadingCard({ reading }: ReadingCardProps) {
  return (
    <div className="rounded-lg border border-border bg-bg-card p-4">
      <div className="mb-3 flex items-center justify-between">
        <span className="text-sm text-text-secondary">
          {new Date(reading.recorded_at).toLocaleString()}
        </span>
        {reading.prediction && (
          <PredictionBadge
            status={reading.prediction.status}
            confidence={reading.prediction.confidence}
          />
        )}
      </div>

      <div className="grid grid-cols-2 gap-3 text-sm">
        <div className="rounded-md bg-bg-secondary p-2">
          <div className="text-text-secondary">Temperature</div>
          <div className="font-mono font-semibold">
            {reading.temperature_celsius}°C
          </div>
        </div>
        <div className="rounded-md bg-bg-secondary p-2">
          <div className="text-text-secondary">Vibration</div>
          <div className="font-mono font-semibold">
            {reading.vibration_mm_s} mm/s
          </div>
        </div>
        <div className="rounded-md bg-bg-secondary p-2">
          <div className="text-text-secondary">Pressure</div>
          <div className="font-mono font-semibold">
            {reading.pressure_psi} PSI
          </div>
        </div>
        <div className="rounded-md bg-bg-secondary p-2">
          <div className="text-text-secondary">Op. Hours</div>
          <div className="font-mono font-semibold">
            {reading.operating_hours}
          </div>
        </div>
      </div>

      {reading.prediction && (
        <div className="mt-3 space-y-2 border-t border-border pt-3 text-sm">
          <div>
            <span className="font-medium text-text-secondary">
              AI Reasoning:{" "}
            </span>
            <span className="text-text-primary">
              {reading.prediction.reasoning}
            </span>
          </div>
          <div>
            <span className="font-medium text-text-secondary">Action: </span>
            <span className="text-text-primary">
              {reading.prediction.recommended_action}
            </span>
          </div>
        </div>
      )}
    </div>
  );
}
