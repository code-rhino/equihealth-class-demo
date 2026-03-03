import { fetchEquipment } from "@/lib/api";
import EquipmentList from "@/components/EquipmentList";
import DashboardRefresher from "@/components/DashboardRefresher";

export const dynamic = "force-dynamic";

export default async function Dashboard() {
  console.log("[NEXT.JS SERVER] ── Dashboard page.tsx rendering ──");
  console.log("[NEXT.JS SERVER] This is a Server Component — this code runs on the server (Node.js), NOT in the browser");
  console.log("[NEXT.JS SERVER] You're seeing this log in your TERMINAL, not in browser dev tools");
  console.log("[NEXT.JS SERVER] dynamic='force-dynamic' → Next.js re-fetches data on every page load (no caching)");

  const equipment = await fetchEquipment();

  const statusCounts = { healthy: 0, warning: 0, critical: 0, unknown: 0 };
  for (const eq of equipment) {
    const status = eq.latest_prediction?.status;
    if (status && status in statusCounts) {
      statusCounts[status as keyof typeof statusCounts]++;
    } else {
      statusCounts.unknown++;
    }
  }

  console.log("[NEXT.JS SERVER] Status counts:", JSON.stringify(statusCounts));
  console.log("[NEXT.JS SERVER] Rendering HTML on the server and sending it to the browser");

  const stats = [
    { label: "Total Equipment", value: equipment.length, color: "text-accent" },
    {
      label: "Healthy",
      value: statusCounts.healthy,
      color: "text-status-healthy",
    },
    {
      label: "Warning",
      value: statusCounts.warning,
      color: "text-status-warning",
    },
    {
      label: "Critical",
      value: statusCounts.critical,
      color: "text-status-critical",
    },
  ];

  return (
    <div className="space-y-6">
      <DashboardRefresher />
      <div>
        <h1 className="text-2xl font-bold text-text-primary">Dashboard</h1>
        <p className="text-text-secondary">
          Monitor equipment health and AI predictions
        </p>
      </div>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        {stats.map((stat) => (
          <div
            key={stat.label}
            className="rounded-xl border border-border bg-bg-card p-4 text-center"
          >
            <div className={`text-3xl font-bold ${stat.color}`}>
              {stat.value}
            </div>
            <div className="mt-1 text-sm text-text-secondary">{stat.label}</div>
          </div>
        ))}
      </div>

      <div>
        <h2 className="mb-4 text-lg font-semibold text-text-primary">
          Equipment
        </h2>
        <EquipmentList equipment={equipment} />
      </div>
    </div>
  );
}
