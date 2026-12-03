import type { Metadata } from "next";
import { WorkQueueShell } from "@/components/work-queue/WorkQueueShell";
import {
  getContainerEscalationTasks,
  getShipments,
  mapContainerEscalationToWQItem,
  mapShipmentToWQItem,
} from "@/lib/api";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Work Queue — Oryzen",
  description:
    "Task-oriented work queue for logistics professionals. View shipments by priority, health, stage, and next required action.",
};

export default async function WorkQueuePage() {
  const [backendShipments, containerTasks] = await Promise.all([
    getShipments(),
    getContainerEscalationTasks(),
  ]);
  const items = backendShipments.length > 0
    ? [
        ...backendShipments.map(mapShipmentToWQItem),
        ...containerTasks.flatMap((task) => {
          const shipment = backendShipments.find(
            (item) => item.id === task.shipment_id,
          );
          return shipment
            ? [mapContainerEscalationToWQItem(task, shipment)]
            : [];
        }),
      ]
    : undefined;

  return (
    <div className="min-h-screen bg-gray-50">
      <WorkQueueShell items={items} />
    </div>
  );
}
