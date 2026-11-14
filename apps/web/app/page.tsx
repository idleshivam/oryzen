import type { Metadata } from "next";
import { WorkQueueShell } from "@/components/work-queue/WorkQueueShell";
import { getShipments, mapShipmentToWQItem } from "@/lib/api";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Work Queue — Oryzen",
  description:
    "Task-oriented work queue for logistics professionals. View shipments by priority, health, stage, and next required action.",
};

export default async function WorkQueuePage() {
  const backendShipments = await getShipments();
  const items = backendShipments.length > 0
    ? backendShipments.map(mapShipmentToWQItem)
    : undefined;

  return (
    <div className="min-h-screen bg-gray-50">
      <WorkQueueShell items={items} />
    </div>
  );
}
