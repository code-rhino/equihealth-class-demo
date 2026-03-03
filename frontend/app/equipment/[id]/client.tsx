"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import ReadingForm from "@/components/ReadingForm";
import { useWebSocket } from "@/lib/useWebSocket";

interface ClientReadingFormProps {
  equipmentId: string;
}

export default function ClientReadingForm({
  equipmentId,
}: ClientReadingFormProps) {
  const router = useRouter();
  const [alert, setAlert] = useState<string | null>(null);

  console.log("[REACT] ClientReadingForm mounted/rendered (Client Component)");
  console.log("[REACT] This component exists because Server Components can't use hooks (useState, useRouter)");
  console.log("[REACT] It wraps ReadingForm and passes router.refresh() as the onSuccess callback");

  // ── WebSocket: listen for real-time updates ──
  // When another browser tab submits a reading for THIS equipment,
  // the server broadcasts it via WebSocket and we refresh the page.
  useWebSocket({
    onMessage: (data) => {
      if (data.type === "new_reading" && data.equipment_id === equipmentId) {
        console.log("[WEBSOCKET] New reading for this equipment — refreshing page");
        router.refresh();
      }

      // Show notification toast if the prediction was critical
      const notification = data.notification as Record<string, unknown> | undefined;
      if (notification && data.equipment_id === equipmentId) {
        console.log("[NOTIFICATION] Critical alert received via WebSocket — showing toast");
        setAlert(notification.message as string);
        setTimeout(() => setAlert(null), 8000);
      }
    },
  });

  return (
    <>
      {alert && (
        <div className="mb-4 animate-pulse rounded-lg border-2 border-status-critical bg-status-critical/10 p-3 text-sm text-status-critical">
          {alert}
        </div>
      )}
      <ReadingForm
        equipmentId={equipmentId}
        onSuccess={() => {
          console.log("[REACT] onSuccess fired → calling router.refresh()");
          console.log("[REACT] router.refresh() re-fetches the Server Component data without a full page reload");
          router.refresh();
        }}
      />
    </>
  );
}
