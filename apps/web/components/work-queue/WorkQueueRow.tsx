// ─── Work Queue Row ───────────────────────────────────────────────────────────
// Iteration 2: "Next Action" is the primary visual focus.
// Shipment ID and customer are secondary context.
// Clicking the row triggers the Quick Preview drawer (not navigation).

import type { WQItem } from "@/lib/mock-work-queue";
import type { WQColumnConfig } from "@/lib/work-queue-roles";
import {
  HealthPill,
  ModeIcon,
  ModeLabel,
  ProgressBar,
  WQAvatar,
  DueDateChip,
  WaitingOnBadge,
  CargoProfileBadge,
  StagePill,
} from "./ui";

interface Props {
  item: WQItem;
  columns: WQColumnConfig;
  onPreview: (item: WQItem) => void;
}

export function WorkQueueRow({ item, columns, onPreview }: Props) {
  const isBlocked = !!item.blockerNote;
  const isCritical = item.health === "Critical";

  return (
    <div
      className={`group flex items-stretch border-b border-gray-100 last:border-b-0 transition-colors cursor-pointer
        ${isCritical ? "bg-red-50/30 hover:bg-red-50/60" : "hover:bg-gray-50/80"}`}
      onClick={() => onPreview(item)}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => e.key === "Enter" && onPreview(item)}
      aria-label={`Open details for ${item.id}`}
    >
      {/* ── Left health accent bar ─────────────────────────────────────── */}
      <div
        className={`w-0.5 shrink-0 ${
          isCritical
            ? "bg-red-500"
            : item.health === "At Risk"
            ? "bg-amber-400"
            : item.health === "Delayed"
            ? "bg-orange-400"
            : "bg-transparent group-hover:bg-gray-200"
        } transition-colors`}
      />

      {/* ── Main content ──────────────────────────────────────────────── */}
      <div className="flex-1 min-w-0 px-5 py-3.5">
        <div className="flex items-start gap-4">

          {/* Mode icon — left anchor */}
          {columns.mode && (
            <div className="shrink-0 mt-0.5">
              <ModeIcon mode={item.mode} />
            </div>
          )}

          {/* ── PRIMARY CONTENT: Next Action ───────────────────────────── */}
          <div className="flex-1 min-w-0">

            {/* Action verb — the most important element on the row */}
            <div className="flex items-start gap-2 flex-wrap">
              <p className={`text-sm font-bold leading-tight ${
                isCritical ? "text-red-800" : "text-gray-900"
              }`}>
                {item.nextActionVerb}
              </p>
              {columns.cargoProfile && (
                <CargoProfileBadge profile={item.cargoProfile} />
              )}
            </div>

            {/* Action detail — secondary context */}
            <p className="text-xs text-gray-500 mt-0.5 leading-snug pr-4">
              {item.nextActionDetail}
            </p>

            {/* Blocker note — only shown when blocked */}
            {isBlocked && (
              <div className="flex items-center gap-1.5 mt-1.5">
                <svg className="h-3 w-3 text-red-400 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M18.364 18.364A9 9 0 005.636 5.636m12.728 12.728A9 9 0 015.636 5.636m12.728 12.728L5.636 5.636" />
                </svg>
                <p className="text-xs text-red-600 font-medium">{item.blockerNote}</p>
              </div>
            )}

            {/* ── Secondary meta row ──────────────────────────────────── */}
            <div className="flex items-center gap-2 mt-2 flex-wrap">
              {/* Waiting On */}
              {columns.waitingOn && item.waitingOn !== "No One" && (
                <WaitingOnBadge waitingOn={item.waitingOn} />
              )}

              {/* Due date */}
              {columns.dueDate && (
                <DueDateChip dueDate={item.dueDate} daysUntilDue={item.daysUntilDue} />
              )}

              {/* Stage */}
              {columns.stage && (
                <StagePill stage={item.stage} />
              )}

              {/* Route — compact on mobile, hidden when no column */}
              {columns.route && (
                <span className="hidden lg:inline-flex items-center gap-1 text-xs text-gray-400">
                  <span className="font-medium text-gray-600">{item.origin}</span>
                  <svg className="h-2.5 w-2.5 text-gray-300" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M5 12h14M12 5l7 7-7 7" />
                  </svg>
                  <span className="font-medium text-gray-600">{item.destination}</span>
                  {columns.mode && (
                    <span className="ml-0.5">
                      · <ModeLabel mode={item.mode} />
                    </span>
                  )}
                </span>
              )}
            </div>

            {/* ── Tertiary: Shipment ID + Customer (secondary info) ──── */}
            <p className="mt-2 text-xs text-gray-400">
              <span className="font-mono tracking-tight text-gray-500">{item.id}</span>
              <span className="mx-1.5 text-gray-300">·</span>
              <span>{item.customer}</span>
            </p>
          </div>

          {/* ── Right column: health, progress, assignee ───────────────── */}
          <div className="flex flex-col items-end gap-2 shrink-0 min-w-[120px]">
            {/* Health pill */}
            {columns.health && (
              <HealthPill health={item.health} score={item.healthScore} />
            )}

            {/* Progress */}
            {columns.progress && (
              <div className="w-28 hidden sm:block">
                <ProgressBar pct={item.completionPct} health={item.health} />
              </div>
            )}

            {/* Assignee */}
            {columns.assignee && (
              <div className="flex items-center gap-1.5">
                <WQAvatar initials={item.assignee.initials} />
                <span className="text-xs text-gray-500 hidden md:block">
                  {item.assignee.name.split(" ")[0]}
                </span>
              </div>
            )}

            {/* Preview hint — on hover */}
            <div className="opacity-0 group-hover:opacity-100 transition-opacity">
              <span className="text-xs text-blue-500 flex items-center gap-1">
                <svg className="h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                  <path strokeLinecap="round" strokeLinejoin="round" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                </svg>
                Preview
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
