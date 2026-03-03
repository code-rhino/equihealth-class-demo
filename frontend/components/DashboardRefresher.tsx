"use client";

// ──────────────────────────────────────────────────────────────
//  DASHBOARD REFRESHER
//  A tiny "invisible" Client Component that listens for WebSocket
//  messages and refreshes the page data when a new reading arrives.
//
//  Why a separate component? The Dashboard page.tsx is a Server
//  Component (it fetches data on the server). Server Components
//  can't use hooks. So we render this small Client Component
//  inside it — it renders nothing visually, but runs the
//  WebSocket hook in the browser.
// ──────────────────────────────────────────────────────────────

import { useRouter } from "next/navigation";
import { useWebSocket } from "@/lib/useWebSocket";

export default function DashboardRefresher() {
  const router = useRouter();

  useWebSocket({
    onMessage: (data) => {
      if (data.type === "new_reading") {
        console.log("[DASHBOARD] New reading received via WebSocket — refreshing dashboard data");
        router.refresh();
      }
    },
  });

  // Renders nothing — this component exists only for its side effects
  return null;
}
