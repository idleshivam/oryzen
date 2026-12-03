// ─── Work Queue Header ────────────────────────────────────────────────────────
// Iteration 4: sticky top nav with role switcher, search, assignee filter,
// and action buttons. Mirrors the Shipment Command Center header design.

"use client";

import { useState } from "react";
import type { WQRole } from "@/lib/work-queue-roles";
import { ROLE_CONFIGS } from "@/lib/work-queue-roles";

interface Props {
  totalCount: number;
  assigneeFilter: string;
  onAssigneeChange: (v: string) => void;
  role: WQRole;
  onRoleChange: (r: WQRole) => void;
}

const ASSIGNEES = ["All", "David Chen", "Sarah Lopez", "Marcus Webb", "Priya Sharma"];

export function WorkQueueHeader({
  totalCount,
  assigneeFilter,
  onAssigneeChange,
  role,
  onRoleChange,
}: Props) {
  const [search, setSearch] = useState("");
  const currentRole = ROLE_CONFIGS[role];

  return (
    <header className="sticky top-0 z-30 bg-white border-b border-gray-200">
      <div className="max-w-screen-xl mx-auto px-6 h-14 flex items-center justify-between gap-3">

        {/* ── Left: breadcrumb ─────────────────────────────────────────── */}
        <nav className="flex items-center gap-1.5 text-sm text-gray-400 min-w-0 shrink-0">
          <span className="font-semibold text-gray-800">Oryzen</span>
          <span>/</span>
          <span className="text-gray-800 font-medium truncate">{currentRole.queueHeading}</span>
          <span className="ml-1 inline-flex items-center justify-center h-5 min-w-5 px-1.5 rounded-full bg-gray-100 text-xs font-semibold text-gray-600 tabular-nums">
            {totalCount}
          </span>
        </nav>

        {/* ── Right: controls ──────────────────────────────────────────── */}
        <div className="flex items-center gap-2 shrink-0 flex-wrap justify-end">

          {/* Role switcher — Iteration 4 */}
          <div className="relative hidden md:block">
            <div className="flex items-center gap-1.5 pl-2 pr-1 py-1 rounded-lg border border-gray-200 bg-gray-50 text-xs cursor-pointer">
              <span>{currentRole.icon}</span>
              <select
                value={role}
                onChange={(e) => onRoleChange(e.target.value as WQRole)}
                className="appearance-none bg-transparent text-xs text-gray-700 pr-5 focus:outline-none cursor-pointer font-medium"
                aria-label="Switch role view"
              >
                {Object.values(ROLE_CONFIGS).map((rc) => (
                  <option key={rc.role} value={rc.role}>
                    {rc.label}
                  </option>
                ))}
              </select>
              <svg
                className="pointer-events-none h-3 w-3 text-gray-400 shrink-0"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth={2.5}
              >
                <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
              </svg>
            </div>
          </div>

          {/* Search */}
          <div className="relative hidden sm:block">
            <svg
              className="absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-gray-400"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth={2}
            >
              <circle cx="11" cy="11" r="8" />
              <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-4.35-4.35" />
            </svg>
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search work items…"
              className="pl-8 pr-3 py-1.5 rounded-lg border border-gray-200 bg-gray-50 text-xs text-gray-700 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent w-44 transition-all"
            />
          </div>

          {/* Assignee filter */}
          <div className="relative">
            <select
              value={assigneeFilter}
              onChange={(e) => onAssigneeChange(e.target.value)}
              className="appearance-none pl-3 pr-7 py-1.5 rounded-lg border border-gray-200 bg-gray-50 text-xs text-gray-700 focus:outline-none focus:ring-2 focus:ring-blue-500 cursor-pointer"
              aria-label="Filter by assignee"
            >
              {ASSIGNEES.map((a) => (
                <option key={a} value={a}>
                  {a === "All" ? "All Assignees" : a}
                </option>
              ))}
            </select>
            <svg
              className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 h-3 w-3 text-gray-400"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth={2.5}
            >
              <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
            </svg>
          </div>

          {/* New Shipment */}
          <button className="inline-flex items-center gap-1.5 rounded-lg border border-gray-200 bg-white px-3 py-1.5 text-xs font-semibold text-gray-600 hover:bg-gray-50 transition-colors">
            <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
            </svg>
            <span className="hidden sm:inline">New Shipment</span>
          </button>

          {/* Export */}
          <button className="inline-flex items-center gap-1.5 rounded-lg border border-gray-200 bg-white px-3 py-1.5 text-xs font-semibold text-gray-600 hover:bg-gray-50 transition-colors">
            <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2M7 10l5 5 5-5M12 15V3" />
            </svg>
            <span className="hidden sm:inline">Export</span>
          </button>
        </div>
      </div>
    </header>
  );
}
