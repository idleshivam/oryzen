// ─── Quick Preview Drawer ─────────────────────────────────────────────────────
// Iteration 3: right-side slide-in drawer that previews a shipment
// without leaving the Work Queue. Triggered on row click.
// ESC key + backdrop click dismiss it.

"use client";

import { useEffect } from "react";
import type { WQItem } from "@/lib/mock-work-queue";
import {
  HealthPill,
  HealthScoreGauge,
  ModeIcon,
  WQAvatar,
  DueDateChip,
  WaitingOnBadge,
  CargoProfileBadge,
  StagePill,
  ProgressBar,
  PriorityBadge,
} from "./ui";

interface Props {
  item: WQItem | null;
  onClose: () => void;
}

// Stage progression for mini-timeline
const STAGES = [
  "Booking Confirmed",
  "Cargo Received",
  "Export Customs",
  "In Transit",
  "At Port",
  "Import Customs",
  "Out for Delivery",
  "Delivered",
];

function MiniTimeline({ currentStage }: { currentStage: string }) {
  const currentIndex = STAGES.indexOf(currentStage);
  return (
    <div className="flex items-center gap-0">
      {STAGES.map((stage, i) => {
        const done    = i < currentIndex;
        const current = i === currentIndex;
        const last    = i === STAGES.length - 1;
        return (
          <div key={stage} className="flex items-center">
            <div
              className={`relative group/dot flex items-center justify-center ${
                current ? "h-3 w-3" : "h-2 w-2"
              } rounded-full transition-all ${
                done
                  ? "bg-emerald-500"
                  : current
                  ? "bg-blue-500 ring-2 ring-blue-200"
                  : "bg-gray-200"
              }`}
              title={stage}
            />
            {!last && (
              <div
                className={`h-px w-4 ${done ? "bg-emerald-300" : "bg-gray-200"}`}
              />
            )}
          </div>
        );
      })}
    </div>
  );
}

function DrawerSection({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div className="space-y-2">
      <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider">{title}</p>
      {children}
    </div>
  );
}

export function QuickPreviewDrawer({ item, onClose }: Props) {
  // Keyboard dismiss
  useEffect(() => {
    if (!item) return;
    const handler = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", handler);
    return () => document.removeEventListener("keydown", handler);
  }, [item, onClose]);

  // Lock body scroll when open
  useEffect(() => {
    if (item) {
      document.body.style.overflow = "hidden";
    } else {
      document.body.style.overflow = "";
    }
    return () => { document.body.style.overflow = ""; };
  }, [item]);

  const isVisible = !!item;

  return (
    <>
      {/* Backdrop */}
      <div
        className={`fixed inset-0 z-40 bg-gray-900/20 backdrop-blur-[1px] transition-opacity duration-200 ${
          isVisible ? "opacity-100" : "opacity-0 pointer-events-none"
        }`}
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Drawer panel */}
      <div
        className={`fixed right-0 top-0 bottom-0 z-50 w-full max-w-md bg-white border-l border-gray-200 shadow-2xl flex flex-col transition-transform duration-300 ease-in-out ${
          isVisible ? "translate-x-0" : "translate-x-full"
        }`}
        role="dialog"
        aria-modal="true"
        aria-label={item ? `Preview: ${item.id}` : "Shipment preview"}
      >
        {item && (
          <>
            {/* ── Drawer header ────────────────────────────────────────── */}
            <div className="flex items-start justify-between px-5 py-4 border-b border-gray-100 shrink-0">
              <div className="flex items-start gap-3">
                <ModeIcon mode={item.mode} />
                <div>
                  <p className="font-mono text-sm font-semibold text-gray-800">{item.id}</p>
                  <p className="text-xs text-gray-500 mt-0.5">{item.customer}</p>
                  <div className="flex items-center gap-1.5 mt-1.5 flex-wrap">
                    <PriorityBadge priority={item.priority} />
                    <CargoProfileBadge profile={item.cargoProfile} />
                  </div>
                </div>
              </div>
              <button
                onClick={onClose}
                className="p-1.5 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100 transition-colors shrink-0 ml-2"
                aria-label="Close preview"
              >
                <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            {/* ── Scrollable body ──────────────────────────────────────── */}
            <div className="flex-1 overflow-y-auto px-5 py-5 space-y-6">

              {/* Next action — hero section */}
              <div
                className={`rounded-xl p-4 border ${
                  item.health === "Critical"
                    ? "bg-red-50 border-red-200"
                    : item.health === "At Risk" || item.health === "Delayed"
                    ? "bg-amber-50 border-amber-200"
                    : "bg-blue-50 border-blue-100"
                }`}
              >
                <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-1.5">Next Action</p>
                <p className={`text-base font-bold leading-snug ${
                  item.health === "Critical" ? "text-red-800" : "text-gray-900"
                }`}>
                  {item.nextActionVerb}
                </p>
                <p className="text-xs text-gray-600 mt-1 leading-relaxed">{item.nextActionDetail}</p>

                {item.blockerNote && (
                  <div className="flex items-start gap-1.5 mt-2 pt-2 border-t border-red-200">
                    <svg className="h-3.5 w-3.5 text-red-400 shrink-0 mt-0.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M18.364 18.364A9 9 0 005.636 5.636m12.728 12.728A9 9 0 015.636 5.636m12.728 12.728L5.636 5.636" />
                    </svg>
                    <p className="text-xs text-red-700 font-medium">{item.blockerNote}</p>
                  </div>
                )}

                {item.waitingOn !== "No One" && (
                  <div className="mt-2.5">
                    <WaitingOnBadge waitingOn={item.waitingOn} />
                  </div>
                )}
              </div>

              {/* Health & Progress */}
              <DrawerSection title="Shipment Health">
                <div className="flex items-center gap-4">
                  {item.healthScore !== undefined && (
                    <HealthScoreGauge
                      score={item.healthScore}
                      health={item.health}
                      size="md"
                    />
                  )}
                  <div className="flex-1 space-y-2">
                    <HealthPill health={item.health} score={item.healthScore} />
                    <ProgressBar pct={item.completionPct} health={item.health} />
                    <p className="text-xs text-gray-400">
                      {item.completionPct}% complete · {item.stage}
                    </p>
                  </div>
                </div>
              </DrawerSection>

              {/* Stage mini-timeline */}
              <DrawerSection title="Journey Progress">
                <div className="py-2">
                  <MiniTimeline currentStage={item.stage} />
                </div>
                <div className="flex items-center gap-2 mt-1">
                  <StagePill stage={item.stage} />
                  <DueDateChip dueDate={item.dueDate} daysUntilDue={item.daysUntilDue} />
                </div>
              </DrawerSection>

              {/* Route */}
              <DrawerSection title="Route">
                <div className="flex items-center gap-3">
                  <div className="flex-1 text-center">
                    <p className="text-sm font-semibold text-gray-800">{item.origin}</p>
                    <p className="text-xs text-gray-400 mt-0.5">Origin</p>
                  </div>
                  <div className="flex items-center gap-1 text-gray-300">
                    <div className="h-px w-6 bg-gray-200" />
                    <svg className="h-3.5 w-3.5 text-gray-300" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M5 12h14M12 5l7 7-7 7" />
                    </svg>
                    <div className="h-px w-6 bg-gray-200" />
                  </div>
                  <div className="flex-1 text-center">
                    <p className="text-sm font-semibold text-gray-800">{item.destination}</p>
                    <p className="text-xs text-gray-400 mt-0.5">Destination</p>
                  </div>
                </div>
              </DrawerSection>

              {/* Assignee */}
              <DrawerSection title="Assigned To">
                <div className="flex items-center gap-2.5">
                  <WQAvatar initials={item.assignee.initials} size="md" />
                  <div>
                    <p className="text-sm font-medium text-gray-800">{item.assignee.name}</p>
                    <p className="text-xs text-gray-400">Primary handler</p>
                  </div>
                </div>
              </DrawerSection>

              {/* Reference info */}
              <DrawerSection title="Reference">
                <div className="space-y-1.5 text-xs">
                  <div className="flex justify-between">
                    <span className="text-gray-400">Shipment ID</span>
                    <span className="font-mono text-gray-700">{item.id}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-400">Reference No.</span>
                    <span className="font-mono text-gray-700">{item.referenceNo}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-400">Mode</span>
                    <span className="text-gray-700">{item.mode}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-400">Cargo Profile</span>
                    <span className="text-gray-700">{item.cargoProfile}</span>
                  </div>
                </div>
              </DrawerSection>
            </div>

            {/* ── Drawer footer ────────────────────────────────────────── */}
            <div className="shrink-0 px-5 py-4 border-t border-gray-100 flex items-center gap-2">
              <a
                href={`/shipment/${item.id}`}
                className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg bg-gray-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-gray-700 transition-colors"
              >
                <svg className="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                </svg>
                Open Full View
              </a>
              <button
                onClick={onClose}
                className="rounded-lg border border-gray-200 px-4 py-2.5 text-sm font-medium text-gray-600 hover:bg-gray-50 transition-colors"
              >
                Close
              </button>
            </div>
          </>
        )}
      </div>
    </>
  );
}
