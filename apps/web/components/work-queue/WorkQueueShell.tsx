// ─── Work Queue Shell ─────────────────────────────────────────────────────────
// Client component that wires all 4 iterations together:
// 1. AI Daily Brief
// 2. Action-first WorkQueueRow
// 3. Quick Preview Drawer
// 4. Role-aware column config + role switcher

"use client";

import { useState, useMemo } from "react";
import {
  mockWorkQueue,
  mockAIDailyBrief,
  groupByPriority,
  computeStats,
  PRIORITY_ORDER,
  type WQItem,
} from "@/lib/mock-work-queue";
import {
  ROLE_CONFIGS,
  DEFAULT_ROLE,
  type WQRole,
} from "@/lib/work-queue-roles";
import { WorkQueueHeader } from "./WorkQueueHeader";
import { WorkQueueStatsBar } from "./WorkQueueStatsBar";
import { WorkQueueGroup } from "./WorkQueueGroup";
import { AIDailyBriefCard } from "./AIDailyBrief";
import { QuickPreviewDrawer } from "./QuickPreviewDrawer";

// ── Empty state ───────────────────────────────────────────────────────────────
function EmptyState({ roleLabel }: { roleLabel: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-24 gap-4 text-center">
      <div className="h-16 w-16 rounded-2xl bg-gray-100 flex items-center justify-center">
        <svg className="h-8 w-8 text-gray-300" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 10V11" />
        </svg>
      </div>
      <div>
        <p className="text-sm font-semibold text-gray-700">No work items in queue</p>
        <p className="text-xs text-gray-400 mt-1">
          No items match the current filter for {roleLabel}. Try switching the assignee or role.
        </p>
      </div>
    </div>
  );
}

// ── Main shell ────────────────────────────────────────────────────────────────
interface WorkQueueShellProps {
  items?: WQItem[];
}

export function WorkQueueShell({ items }: WorkQueueShellProps = {}) {
  const [role, setRole] = useState<WQRole>(DEFAULT_ROLE);
  const [assigneeFilter, setAssigneeFilter] = useState("All");
  const [previewItem, setPreviewItem] = useState<WQItem | null>(null);

  const baseItems = items && items.length > 0 ? items : mockWorkQueue;

  const roleConfig = ROLE_CONFIGS[role];

  const filteredItems: WQItem[] = useMemo(() => {
    if (assigneeFilter === "All") return baseItems;
    return baseItems.filter((i) => i.assignee.name === assigneeFilter);
  }, [assigneeFilter, baseItems]);

  const stats = useMemo(() => computeStats(filteredItems), [filteredItems]);
  const grouped = useMemo(() => groupByPriority(filteredItems), [filteredItems]);
  const hasItems = filteredItems.length > 0;

  return (
    <>
      {/* ── Sticky header ──────────────────────────────────────────────── */}
      <WorkQueueHeader
        totalCount={filteredItems.length}
        assigneeFilter={assigneeFilter}
        onAssigneeChange={setAssigneeFilter}
        role={role}
        onRoleChange={setRole}
      />

      {/* ── Main body ──────────────────────────────────────────────────── */}
      <main className="max-w-screen-xl mx-auto px-6 py-6 space-y-5 pb-12">

        {/* Iteration 1: AI Daily Brief */}
        <AIDailyBriefCard brief={mockAIDailyBrief} />

        {/* Stats bar — role-aware tiles */}
        <WorkQueueStatsBar
          stats={stats}
          visibleTiles={roleConfig.statTiles}
        />

        {/* Context bar: queue heading + live indicator */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-base font-bold text-gray-900 leading-none">
              {assigneeFilter === "All"
                ? roleConfig.queueHeading
                : `${assigneeFilter}'s Queue`}
            </h1>
            <p className="text-xs text-gray-400 mt-1">
              {roleConfig.contextMessage} · {filteredItems.length} work item{filteredItems.length !== 1 ? "s" : ""}
            </p>
          </div>
          <div className="hidden sm:flex items-center gap-1.5 text-xs text-gray-400">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
            Live · Updated just now
          </div>
        </div>

        {/* Priority groups — Iteration 2 + 3 + 4 */}
        {hasItems ? (
          <div className="space-y-4">
            {PRIORITY_ORDER.map((priority) => {
              const items = grouped[priority];
              if (items.length === 0) return null;
              return (
                <WorkQueueGroup
                  key={priority}
                  priority={priority}
                  items={items}
                  columns={roleConfig.columns}
                  onPreview={setPreviewItem}
                  defaultOpen={priority === "High" || priority === "Medium"}
                />
              );
            })}
          </div>
        ) : (
          <EmptyState roleLabel={roleConfig.label} />
        )}
      </main>

      {/* Iteration 3: Quick Preview Drawer */}
      <QuickPreviewDrawer
        item={previewItem}
        onClose={() => setPreviewItem(null)}
      />
    </>
  );
}
