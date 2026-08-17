import type { Metadata } from "next";
import { WorkQueueShell } from "@/components/work-queue/WorkQueueShell";

export const metadata: Metadata = {
  title: "Work Queue — Oryzen",
  description:
    "Task-oriented work queue for logistics professionals. View shipments by priority, health, stage, and next required action.",
};

export default function WorkQueuePage() {
  return (
    <div className="min-h-screen bg-gray-50">
      <WorkQueueShell />
    </div>
  );
}
