// ─── Work Queue Stats Bar ─────────────────────────────────────────────────────
// Top-of-page summary metrics — role-aware (only shows tiles defined per role).

import type { WorkQueueStats } from "@/lib/mock-work-queue";

interface TileConfig {
  key: string;
  label: string;
  value: number | string;
  sub: string;
  accentColor: string;
  valueColor: (v: number | string) => string;
  icon: React.ReactNode;
}

interface Props {
  stats: WorkQueueStats;
  visibleTiles: Array<"total" | "critical" | "atRisk" | "overdue" | "onTrack" | "health">;
}

const tileIcon = {
  total: (
    <svg className="h-4 w-4 text-blue-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 10V11" />
    </svg>
  ),
  critical: (
    <svg className="h-4 w-4 text-red-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v4m0 4h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" />
    </svg>
  ),
  atRisk: (
    <svg className="h-4 w-4 text-amber-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <circle cx="12" cy="12" r="10" />
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4m0 4h.01" />
    </svg>
  ),
  overdue: (
    <svg className="h-4 w-4 text-orange-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <circle cx="12" cy="12" r="10" />
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 6v6l4 2" />
    </svg>
  ),
  onTrack: (
    <svg className="h-4 w-4 text-emerald-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
    </svg>
  ),
  health: (
    <svg className="h-4 w-4 text-indigo-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}>
      <path strokeLinecap="round" strokeLinejoin="round" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
    </svg>
  ),
};

export function WorkQueueStatsBar({ stats, visibleTiles }: Props) {
  const tileData: Record<string, { label: string; value: number | string; sub: string; accent: string; critical: boolean }> = {
    total:    { label: "Active Work Items", value: stats.totalShipments,  sub: "In your queue",         accent: "border-t-blue-500",    critical: false },
    critical: { label: "Critical",         value: stats.critical,         sub: "Immediate action needed", accent: "border-t-red-500",     critical: stats.critical > 0 },
    atRisk:   { label: "At Risk",          value: stats.atRisk,           sub: "Close monitoring needed", accent: "border-t-amber-400",   critical: false },
    overdue:  { label: "Overdue Actions",  value: stats.overdueActions,   sub: "Past deadline",          accent: "border-t-orange-500",  critical: stats.overdueActions > 0 },
    onTrack:  { label: "On Track",         value: stats.onTrack,          sub: "Progressing normally",   accent: "border-t-emerald-500", critical: false },
    health:   { label: "Avg Health Score", value: `${stats.avgHealthScore}`, sub: "AI-generated score",  accent: "border-t-indigo-400",  critical: false },
  };

  const cols = visibleTiles.length <= 3
    ? "grid-cols-2 sm:grid-cols-3"
    : visibleTiles.length <= 4
    ? "grid-cols-2 sm:grid-cols-4"
    : "grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 xl:grid-cols-6";

  return (
    <div className={`grid ${cols} gap-3`}>
      {visibleTiles.map((key) => {
        const t = tileData[key];
        if (!t) return null;
        const isCriticalAlert = t.critical && typeof t.value === "number" && t.value > 0;
        return (
          <div
            key={key}
            className={`bg-white border border-gray-200 rounded-xl border-t-2 ${t.accent} p-4 flex flex-col gap-1.5`}
          >
            <div className="flex items-center justify-between">
              <p className="text-xs font-medium text-gray-400 uppercase tracking-wider leading-none">
                {t.label}
              </p>
              <div className="relative">
                {tileIcon[key as keyof typeof tileIcon]}
                {isCriticalAlert && (
                  <span className="absolute -top-0.5 -right-0.5 h-2 w-2 rounded-full bg-red-500 ring-1 ring-white animate-pulse" />
                )}
              </div>
            </div>
            <p className={`text-2xl font-bold tabular-nums leading-none ${
              isCriticalAlert ? "text-red-600" : "text-gray-900"
            }`}>
              {t.value}
            </p>
            <p className="text-xs text-gray-400 leading-tight">{t.sub}</p>
          </div>
        );
      })}
    </div>
  );
}
