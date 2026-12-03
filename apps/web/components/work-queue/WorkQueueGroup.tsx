// ─── Work Queue Priority Group ────────────────────────────────────────────────
// Collapsible group of work items for a single priority level.
// Role-aware: passes column config down to each row.

"use client";

import { useState } from "react";
import type { WQItem, WQPriority } from "@/lib/mock-work-queue";
import type { WQColumnConfig } from "@/lib/work-queue-roles";
import { PriorityGroupHeader } from "./ui";
import { WorkQueueRow } from "./WorkQueueRow";

interface Props {
  priority: WQPriority;
  items: WQItem[];
  columns: WQColumnConfig;
  onPreview: (item: WQItem) => void;
  defaultOpen?: boolean;
}

export function WorkQueueGroup({
  priority,
  items,
  columns,
  onPreview,
  defaultOpen = true,
}: Props) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
      {/* Group header — clickable to collapse */}
      <button
        className="w-full text-left focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-inset"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-label={`${priority} priority group — ${items.length} work items`}
      >
        <PriorityGroupHeader priority={priority} count={items.length} isOpen={open} />
      </button>

      {/* Rows */}
      {open && (
        <div>
          {items.map((item) => (
            <WorkQueueRow
              key={item.queueItemId ?? item.id}
              item={item}
              columns={columns}
              onPreview={onPreview}
            />
          ))}
        </div>
      )}
    </div>
  );
}
