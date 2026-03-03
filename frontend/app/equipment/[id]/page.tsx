import Link from "next/link";
import { fetchEquipmentDetail } from "@/lib/api";
import PredictionBadge from "@/components/PredictionBadge";
import ReadingCard from "@/components/ReadingCard";
import ReadingsChart from "@/components/ReadingsChart";
import ClientReadingForm from "./client";

export const dynamic = "force-dynamic";

export default async function EquipmentDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  console.log("[NEXT.JS SERVER] ── Equipment detail page rendering ──");
  console.log(`[NEXT.JS SERVER] Route: /equipment/${id}`);
  console.log("[NEXT.JS SERVER] 'params' is a Promise in Next.js 15+ — we await it to get the dynamic route segment [id]");
  console.log("[NEXT.JS SERVER] Fetching equipment detail from FastAPI...");

  const equipment = await fetchEquipmentDetail(id);

  const latestPrediction =
    equipment.readings.length > 0
      ? equipment.readings[0]?.prediction
      : null;

  console.log(`[NEXT.JS SERVER] Rendering '${equipment.name}' with ${equipment.readings.length} readings`);
  console.log(`[NEXT.JS SERVER] Latest prediction: ${latestPrediction?.status || "none"}`);
  console.log("[NEXT.JS SERVER] The ReadingForm below is a Client Component ('use client') — it will hydrate in the browser");
  console.log("[NEXT.JS SERVER] (Server Components can't handle onClick/onChange — that's what Client Components are for)");

  return (
    <div className="space-y-6">
      <div>
        <Link
          href="/"
          className="mb-2 inline-block text-sm text-accent hover:underline"
        >
          &larr; Back to Dashboard
        </Link>
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-bold text-text-primary">
              {equipment.name}
            </h1>
            <p className="text-text-secondary">{equipment.type}</p>
            <p className="text-sm text-text-secondary">
              {equipment.location} &middot; Installed{" "}
              {new Date(equipment.installed_date).toLocaleDateString()}
            </p>
          </div>
          <div className="flex items-center gap-3">
            {latestPrediction && (
              <PredictionBadge
                status={latestPrediction.status}
                confidence={latestPrediction.confidence}
              />
            )}
            <a
              href={`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/equipment/${id}/export`}
              download
              className="rounded-lg border border-border bg-bg-card px-3 py-1.5 text-sm text-text-secondary transition-colors hover:bg-bg-input hover:text-text-primary"
            >
              Export CSV
            </a>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Left column: Form + Chart */}
        <div className="space-y-6">
          <div className="rounded-xl border border-border bg-bg-card p-5">
            <h2 className="mb-4 text-lg font-semibold text-text-primary">
              Submit New Reading
            </h2>
            <ClientReadingForm equipmentId={id} />
          </div>

          <ReadingsChart readings={equipment.readings} />
        </div>

        {/* Right column: Reading history */}
        <div>
          <h2 className="mb-4 text-lg font-semibold text-text-primary">
            Reading History
          </h2>
          <div className="space-y-3">
            {equipment.readings.length === 0 ? (
              <p className="text-text-secondary">No readings recorded yet.</p>
            ) : (
              equipment.readings.map((reading) => (
                <ReadingCard key={reading.id} reading={reading} />
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
