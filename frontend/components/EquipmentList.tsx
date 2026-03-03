import Link from "next/link";
import type { EquipmentRead } from "@/lib/api";
import PredictionBadge from "./PredictionBadge";

interface EquipmentListProps {
  equipment: EquipmentRead[];
}

export default function EquipmentList({ equipment }: EquipmentListProps) {
  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
      {equipment.map((eq) => (
        <Link
          key={eq.id}
          href={`/equipment/${eq.id}`}
          className="block rounded-xl border border-border bg-bg-card p-5 transition-colors hover:border-accent/50"
        >
          <div className="mb-3 flex items-start justify-between">
            <div>
              <h3 className="font-semibold text-text-primary">{eq.name}</h3>
              <p className="text-sm text-text-secondary">{eq.type}</p>
            </div>
            {eq.latest_prediction && (
              <PredictionBadge
                status={eq.latest_prediction.status}
                confidence={eq.latest_prediction.confidence}
              />
            )}
          </div>
          <div className="space-y-1 text-sm text-text-secondary">
            <p>Location: {eq.location}</p>
            <p>Installed: {new Date(eq.installed_date).toLocaleDateString()}</p>
          </div>
          {eq.latest_reading && (
            <div className="mt-3 grid grid-cols-2 gap-2 border-t border-border pt-3 text-xs">
              <div>
                <span className="text-text-secondary">Temp: </span>
                <span className="font-mono">
                  {eq.latest_reading.temperature_celsius}°C
                </span>
              </div>
              <div>
                <span className="text-text-secondary">Vibration: </span>
                <span className="font-mono">
                  {eq.latest_reading.vibration_mm_s} mm/s
                </span>
              </div>
              <div>
                <span className="text-text-secondary">Pressure: </span>
                <span className="font-mono">
                  {eq.latest_reading.pressure_psi} PSI
                </span>
              </div>
              <div>
                <span className="text-text-secondary">Hours: </span>
                <span className="font-mono">
                  {eq.latest_reading.operating_hours}
                </span>
              </div>
            </div>
          )}
        </Link>
      ))}
    </div>
  );
}
