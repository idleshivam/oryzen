// ─── Work Queue Shared UI Primitives ─────────────────────────────────────────
// Extends the existing design language from components/shipment/ui.tsx
// All iterations' primitives live here to avoid duplication.

import React from "react";
import type {
  WQHealth,
  WQMode,
  WQPriority,
  WQWaitingOn,
  WQCargoProfile,
} from "@/lib/mock-work-queue";

// ── Health Pill (with optional numeric score) ─────────────────────────────────
const healthConfig: Record<
  WQHealth,
  { dot: string; text: string; bg: string; ring: string }
> = {
  "On Track": {
    dot:  "bg-emerald-500",
    text: "text-emerald-700",
    bg:   "bg-emerald-50",
    ring: "ring-emerald-200",
  },
  "At Risk": {
    dot:  "bg-amber-500",
    text: "text-amber-700",
    bg:   "bg-amber-50",
    ring: "ring-amber-200",
  },
  Critical: {
    dot:  "bg-red-500 animate-pulse",
    text: "text-red-700",
    bg:   "bg-red-50",
    ring: "ring-red-300",
  },
  Delayed: {
    dot:  "bg-orange-500",
    text: "text-orange-700",
    bg:   "bg-orange-50",
    ring: "ring-orange-200",
  },
};

interface HealthPillProps {
  health: WQHealth;
  score?: number; // 0-100
}

export function HealthPill({ health, score }: HealthPillProps) {
  const c = healthConfig[health];
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ${c.text} ${c.bg} ${c.ring}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full shrink-0 ${c.dot}`} />
      {health}
      {score !== undefined && (
        <span className="opacity-60 font-normal">· {score}</span>
      )}
    </span>
  );
}

// ── Health Score Gauge (compact, for cards / drawer) ──────────────────────────
interface HealthScoreGaugeProps {
  score: number; // 0–100
  health: WQHealth;
  size?: "sm" | "md";
}

export function HealthScoreGauge({ score, health, size = "md" }: HealthScoreGaugeProps) {
  const radius = size === "sm" ? 18 : 28;
  const stroke = size === "sm" ? 3.5 : 4.5;
  const viewSize = (radius + stroke) * 2;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference - (score / 100) * circumference;

  const trackColor = "stroke-gray-100";
  const arcColor =
    score >= 80
      ? "stroke-emerald-500"
      : score >= 60
      ? "stroke-blue-500"
      : score >= 40
      ? "stroke-amber-400"
      : "stroke-red-500";

  const textSize = size === "sm" ? "text-sm font-bold" : "text-lg font-bold";

  return (
    <div className="relative inline-flex items-center justify-center">
      <svg
        width={viewSize}
        height={viewSize}
        viewBox={`0 0 ${viewSize} ${viewSize}`}
        className="-rotate-90"
      >
        <circle
          cx={viewSize / 2}
          cy={viewSize / 2}
          r={radius}
          fill="none"
          strokeWidth={stroke}
          className={trackColor}
        />
        <circle
          cx={viewSize / 2}
          cy={viewSize / 2}
          r={radius}
          fill="none"
          strokeWidth={stroke}
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
          strokeLinecap="round"
          className={`${arcColor} transition-all duration-700`}
        />
      </svg>
      <span className={`absolute ${textSize} text-gray-900`}>{score}</span>
    </div>
  );
}

// ── Priority Badge ────────────────────────────────────────────────────────────
const priorityConfig: Record<
  WQPriority,
  { text: string; bg: string; ring: string }
> = {
  High:   { text: "text-red-700",   bg: "bg-red-50",   ring: "ring-red-200"   },
  Medium: { text: "text-amber-700", bg: "bg-amber-50", ring: "ring-amber-200" },
  Low:    { text: "text-gray-600",  bg: "bg-gray-100", ring: "ring-gray-200"  },
};

export function PriorityBadge({ priority }: { priority: WQPriority }) {
  const c = priorityConfig[priority];
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ${c.text} ${c.bg} ${c.ring}`}
    >
      {priority}
    </span>
  );
}

// ── Waiting On Badge ──────────────────────────────────────────────────────────
const waitingConfig: Record<
  WQWaitingOn,
  { icon: React.ReactNode; text: string; bg: string; ring: string }
> = {
  Customer: {
    icon: <svg className="h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" /></svg>,
    text: "text-violet-700",
    bg:   "bg-violet-50",
    ring: "ring-violet-200",
  },
  Carrier: {
    icon: <svg className="h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" d="M3 17l1.5-6h15L21 17M4 11V7l8-3 8 3v4" /></svg>,
    text: "text-blue-700",
    bg:   "bg-blue-50",
    ring: "ring-blue-200",
  },
  Customs: {
    icon: <svg className="h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}><rect x="3" y="4" width="18" height="18" rx="2" /><path strokeLinecap="round" d="M16 2v4M8 2v4M3 10h18" /></svg>,
    text: "text-orange-700",
    bg:   "bg-orange-50",
    ring: "ring-orange-200",
  },
  Finance: {
    icon: <svg className="h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.592 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.592-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>,
    text: "text-emerald-700",
    bg:   "bg-emerald-50",
    ring: "ring-emerald-200",
  },
  Warehouse: {
    icon: <svg className="h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" d="M3 9l9-7 9 7v11a2 2 0 01-2 2H5a2 2 0 01-2-2z" /><polyline points="9 22 9 12 15 12 15 22" /></svg>,
    text: "text-cyan-700",
    bg:   "bg-cyan-50",
    ring: "ring-cyan-200",
  },
  "Documentation Team": {
    icon: <svg className="h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>,
    text: "text-rose-700",
    bg:   "bg-rose-50",
    ring: "ring-rose-200",
  },
  "No One": {
    icon: <svg className="h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}><path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>,
    text: "text-gray-500",
    bg:   "bg-gray-50",
    ring: "ring-gray-200",
  },
};

export function WaitingOnBadge({ waitingOn }: { waitingOn: WQWaitingOn }) {
  const c = waitingConfig[waitingOn];
  if (waitingOn === "No One") return null;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ring-1 ${c.text} ${c.bg} ${c.ring}`}
    >
      {c.icon}
      <span>Waiting: {waitingOn}</span>
    </span>
  );
}

// ── Cargo Profile Badge ───────────────────────────────────────────────────────
const cargoConfig: Record<
  WQCargoProfile,
  { icon: string; text: string; bg: string; ring: string; show: boolean }
> = {
  "Standard":        { icon: "📦", text: "text-gray-500",    bg: "bg-gray-50",     ring: "ring-gray-200",    show: false },
  "Dangerous Goods": { icon: "⚠️", text: "text-red-700",     bg: "bg-red-50",      ring: "ring-red-200",     show: true },
  "Reefer":          { icon: "❄️", text: "text-cyan-700",    bg: "bg-cyan-50",     ring: "ring-cyan-200",    show: true },
  "Out of Gauge":    { icon: "↔️", text: "text-purple-700",  bg: "bg-purple-50",   ring: "ring-purple-200",  show: true },
  "High Value":      { icon: "💎", text: "text-amber-700",   bg: "bg-amber-50",    ring: "ring-amber-200",   show: true },
  "Perishable":      { icon: "🌿", text: "text-green-700",   bg: "bg-green-50",    ring: "ring-green-200",   show: true },
  "Live Animals":    { icon: "🐾", text: "text-orange-700",  bg: "bg-orange-50",   ring: "ring-orange-200",  show: true },
};

export function CargoProfileBadge({ profile }: { profile: WQCargoProfile }) {
  const c = cargoConfig[profile];
  if (!c.show) return null; // Standard cargo shows no badge (implicit)
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-xs font-medium ring-1 ${c.text} ${c.bg} ${c.ring}`}
      title={profile}
    >
      <span className="text-[10px] leading-none">{c.icon}</span>
      {profile}
    </span>
  );
}

// ── Mode Icon ─────────────────────────────────────────────────────────────────
const modeIconSvg: Record<WQMode, React.ReactNode> = {
  "Ocean FCL": (
    <svg className="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M3 17l1.5-6h15L21 17M7 17v2m10-2v2M4 11V7l8-3 8 3v4" />
    </svg>
  ),
  "Ocean LCL": (
    <svg className="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M3 17l1.5-6h15L21 17M7 17v2m10-2v2M4 11V7l8-3 8 3v4" />
      <path strokeLinecap="round" strokeLinejoin="round" d="M8 11h8" />
    </svg>
  ),
  Air: (
    <svg className="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 19l-1-5.5L3 12l8-1.5L12 5l1 5.5 8 1.5-8 1.5L12 19z" />
    </svg>
  ),
  Road: (
    <svg className="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <rect x="1" y="3" width="15" height="13" rx="1" />
      <path strokeLinecap="round" strokeLinejoin="round" d="M16 8h4l3 3v5h-7V8z" />
      <circle cx="5.5" cy="18.5" r="2.5" />
      <circle cx="18.5" cy="18.5" r="2.5" />
    </svg>
  ),
};

const modeBgColor: Record<WQMode, string> = {
  "Ocean FCL": "bg-blue-50 text-blue-600",
  "Ocean LCL": "bg-indigo-50 text-indigo-600",
  Air:         "bg-sky-50 text-sky-600",
  Road:        "bg-amber-50 text-amber-600",
};

export function ModeIcon({ mode }: { mode: WQMode }) {
  return (
    <span
      className={`inline-flex items-center justify-center h-8 w-8 rounded-lg shrink-0 ${modeBgColor[mode]}`}
      title={mode}
    >
      {modeIconSvg[mode]}
    </span>
  );
}

// ── Mode Label (short) ─────────────────────────────────────────────────────────
const modeLabel: Record<WQMode, string> = {
  "Ocean FCL": "FCL",
  "Ocean LCL": "LCL",
  Air:         "Air",
  Road:        "Road",
};

export function ModeLabel({ mode }: { mode: WQMode }) {
  return (
    <span className={`text-xs font-semibold ${modeBgColor[mode].split(" ")[1]}`}>
      {modeLabel[mode]}
    </span>
  );
}

// ── Progress Bar ──────────────────────────────────────────────────────────────
interface ProgressBarProps {
  pct: number;
  health: WQHealth;
}

export function ProgressBar({ pct, health }: ProgressBarProps) {
  const barColor =
    health === "Critical"
      ? "bg-red-500"
      : health === "At Risk"
      ? "bg-amber-400"
      : health === "Delayed"
      ? "bg-orange-400"
      : pct === 100
      ? "bg-emerald-500"
      : "bg-blue-500";

  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1.5 bg-gray-100 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full ${barColor}`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="text-xs text-gray-400 w-7 text-right tabular-nums">{pct}%</span>
    </div>
  );
}

// ── Avatar ────────────────────────────────────────────────────────────────────
const avatarPalette: string[] = [
  "bg-blue-100 text-blue-700",
  "bg-violet-100 text-violet-700",
  "bg-emerald-100 text-emerald-700",
  "bg-amber-100 text-amber-700",
  "bg-rose-100 text-rose-700",
  "bg-cyan-100 text-cyan-700",
];

export function WQAvatar({
  initials,
  size = "sm",
}: {
  initials: string;
  size?: "sm" | "md" | "lg";
}) {
  const idx = initials.charCodeAt(0) % avatarPalette.length;
  const sizeClass =
    size === "lg" ? "h-9 w-9 text-sm" : size === "md" ? "h-8 w-8 text-xs" : "h-6 w-6 text-xs";
  return (
    <div
      className={`flex items-center justify-center rounded-full font-semibold shrink-0 ${sizeClass} ${avatarPalette[idx]}`}
    >
      {initials}
    </div>
  );
}

// ── Due Date chip ─────────────────────────────────────────────────────────────
export function DueDateChip({
  dueDate,
  daysUntilDue,
}: {
  dueDate: string;
  daysUntilDue: number;
}) {
  const overdue = daysUntilDue < 0;
  const urgent  = daysUntilDue >= 0 && daysUntilDue <= 3;

  const colorClass = overdue
    ? "text-red-700 bg-red-50 ring-red-200"
    : urgent
    ? "text-amber-700 bg-amber-50 ring-amber-200"
    : "text-gray-500 bg-gray-50 ring-gray-200";

  const label =
    daysUntilDue === 0
      ? "Due today"
      : overdue
      ? `${Math.abs(daysUntilDue)}d overdue`
      : daysUntilDue === 1
      ? "Due tomorrow"
      : `${daysUntilDue}d left`;

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ring-1 tabular-nums ${colorClass}`}
    >
      <svg className="h-3 w-3 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
        <rect x="3" y="4" width="18" height="18" rx="2" />
        <path strokeLinecap="round" d="M16 2v4M8 2v4M3 10h18" />
      </svg>
      {label}
      <span className="opacity-50">{dueDate}</span>
    </span>
  );
}

// ── Stage Pill ────────────────────────────────────────────────────────────────
const stageShort: Record<string, string> = {
  "Booking Confirmed": "Booking",
  "Cargo Received":    "Cargo Rcvd",
  "Export Customs":    "Exp. Customs",
  "In Transit":        "In Transit",
  "At Port":           "At Port",
  "Import Customs":    "Imp. Customs",
  "Out for Delivery":  "Out for Del.",
  "Delivered":         "Delivered",
};

export function StagePill({ stage }: { stage: string }) {
  const isDelivered = stage === "Delivered";
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ${
        isDelivered
          ? "bg-emerald-50 text-emerald-700 ring-emerald-200"
          : "bg-gray-100 text-gray-600 ring-gray-200"
      }`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full shrink-0 ${
          isDelivered ? "bg-emerald-500" : "bg-blue-400"
        }`}
      />
      {stageShort[stage] ?? stage}
    </span>
  );
}

// ── Priority Group Header ─────────────────────────────────────────────────────
const priorityGroupStyle: Record<
  WQPriority,
  { accent: string; labelBg: string; icon: React.ReactNode; description: string }
> = {
  High: {
    accent: "border-l-red-500",
    labelBg: "bg-red-500 text-white",
    description: "Requires immediate attention",
    icon: (
      <svg className="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v4m0 4h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" />
      </svg>
    ),
  },
  Medium: {
    accent: "border-l-amber-400",
    labelBg: "bg-amber-400 text-white",
    description: "Action needed this week",
    icon: (
      <svg className="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}>
        <circle cx="12" cy="12" r="10" />
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4m0 4h.01" />
      </svg>
    ),
  },
  Low: {
    accent: "border-l-gray-300",
    labelBg: "bg-gray-400 text-white",
    description: "Monitor and maintain",
    icon: (
      <svg className="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}>
        <circle cx="12" cy="12" r="10" />
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 16v-4m0-4h.01" />
      </svg>
    ),
  },
};

export function PriorityGroupHeader({
  priority,
  count,
  isOpen,
}: {
  priority: WQPriority;
  count: number;
  isOpen: boolean;
}) {
  const s = priorityGroupStyle[priority];
  return (
    <div
      className={`flex items-center gap-3 px-5 py-3 border-l-4 ${s.accent} bg-white border-b border-gray-100`}
    >
      <span
        className={`inline-flex items-center justify-center h-6 w-6 rounded ${s.labelBg}`}
      >
        {s.icon}
      </span>
      <div className="flex-1 min-w-0">
        <span className="text-sm font-bold text-gray-800">{priority} Priority</span>
        <span className="ml-2 text-xs text-gray-400 hidden sm:inline">{s.description}</span>
      </div>
      <span className="text-xs font-semibold text-gray-500 bg-gray-100 rounded-full px-2.5 py-0.5">
        {count}
      </span>
      <svg
        className={`h-4 w-4 text-gray-400 transition-transform duration-200 ${isOpen ? "rotate-0" : "-rotate-90"}`}
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth={2}
      >
        <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
      </svg>
    </div>
  );
}
