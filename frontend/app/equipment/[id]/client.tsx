"use client";

import { useRouter } from "next/navigation";
import ReadingForm from "@/components/ReadingForm";

interface ClientReadingFormProps {
  equipmentId: string;
}

export default function ClientReadingForm({
  equipmentId,
}: ClientReadingFormProps) {
  const router = useRouter();

  console.log("[REACT] ClientReadingForm mounted/rendered (Client Component)");
  console.log("[REACT] This component exists because Server Components can't use hooks (useState, useRouter)");
  console.log("[REACT] It wraps ReadingForm and passes router.refresh() as the onSuccess callback");

  return (
    <ReadingForm
      equipmentId={equipmentId}
      onSuccess={() => {
        console.log("[REACT] onSuccess fired → calling router.refresh()");
        console.log("[REACT] router.refresh() re-fetches the Server Component data without a full page reload");
        router.refresh();
      }}
    />
  );
}
