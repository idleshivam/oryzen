// ─── AI Daily Brief ───────────────────────────────────────────────────────────
// Iteration 1: collapsible AI assistant section at top of Work Queue page.
// Feels intelligent but not overwhelming — calm, minimal, informative.

"use client";

import { useState } from "react";
import type { AIDailyBrief } from "@/lib/mock-work-queue";

interface Props {
  brief: AIDailyBrief;
}

const typeConfig = {
  warning: {
    icon: (
      <svg className="h-3.5 w-3.5 shrink-0 mt-0.5 text-amber-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v4m0 4h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" />
      </svg>
    ),
    textClass: "text-amber-800",
  },
  info: {
    icon: (
      <svg className="h-3.5 w-3.5 shrink-0 mt-0.5 text-blue-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
        <circle cx="12" cy="12" r="10" />
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4m0 4h.01" />
      </svg>
    ),
    textClass: "text-blue-800",
  },
  success: {
    icon: (
      <svg className="h-3.5 w-3.5 shrink-0 mt-0.5 text-emerald-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
    textClass: "text-emerald-800",
  },
  neutral: {
    icon: (
      <svg className="h-3.5 w-3.5 shrink-0 mt-0.5 text-gray-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
        <circle cx="12" cy="12" r="10" />
        <path strokeLinecap="round" strokeLinejoin="round" d="M8 12h8" />
      </svg>
    ),
    textClass: "text-gray-600",
  },
};

export function AIDailyBriefCard({ brief }: Props) {
  const [open, setOpen] = useState(true);
  const [dismissed, setDismissed] = useState(false);

  if (dismissed) return null;

  return (
    <div
      className={`relative bg-white border border-gray-200 rounded-xl overflow-hidden transition-all duration-300 ${
        open ? "shadow-sm" : ""
      }`}
    >
      {/* Left accent bar — subtle blue gradient to signal AI */}
      <div className="absolute left-0 top-0 bottom-0 w-0.5 bg-gradient-to-b from-blue-400 via-indigo-400 to-violet-400" />

      {/* Header */}
      <div
        className="flex items-center gap-3 px-5 py-3 cursor-pointer select-none"
        onClick={() => setOpen((o) => !o)}
        role="button"
        aria-expanded={open}
        aria-label="Toggle AI Daily Brief"
      >
        {/* AI spark icon */}
        <div className="flex items-center justify-center h-7 w-7 rounded-lg bg-gradient-to-br from-blue-50 to-indigo-50 border border-indigo-100 shrink-0">
          <svg
            className="h-3.5 w-3.5 text-indigo-500"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth={2}
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
            />
          </svg>
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <p className="text-sm font-semibold text-gray-800">AI Daily Brief</p>
            <span className="inline-flex items-center rounded-full bg-indigo-50 px-2 py-0.5 text-xs font-medium text-indigo-600 ring-1 ring-indigo-100">
              Beta
            </span>
          </div>
          {!open && (
            <p className="text-xs text-gray-400 mt-0.5">
              {brief.items.filter((i) => i.type === "warning").length} items need attention — Est. {brief.estimatedWorkload} workload
            </p>
          )}
        </div>

        {/* Right: workload + controls */}
        <div className="flex items-center gap-3 shrink-0">
          {open && (
            <div className="hidden sm:flex items-center gap-1.5 text-xs text-gray-400 border border-gray-200 rounded-full px-3 py-1">
              <svg className="h-3 w-3 text-gray-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
                <circle cx="12" cy="12" r="10" />
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 6v6l4 2" />
              </svg>
              <span className="font-medium text-gray-600">{brief.estimatedWorkload}</span>
              <span>est. workload today</span>
            </div>
          )}

          {/* Collapse arrow */}
          <svg
            className={`h-4 w-4 text-gray-400 transition-transform duration-200 ${open ? "rotate-0" : "-rotate-90"}`}
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth={2}
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
          </svg>

          {/* Dismiss */}
          <button
            className="p-1 rounded text-gray-300 hover:text-gray-500 hover:bg-gray-100 transition-colors"
            onClick={(e) => {
              e.stopPropagation();
              setDismissed(true);
            }}
            aria-label="Dismiss AI Daily Brief"
          >
            <svg className="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      </div>

      {/* Body */}
      {open && (
        <div className="px-5 pb-4 border-t border-gray-100">
          <div className="pt-3 space-y-2">
            {brief.items.map((item, i) => {
              const cfg = typeConfig[item.type];
              return (
                <div key={i} className="flex items-start gap-2.5">
                  {cfg.icon}
                  <p className={`text-xs leading-relaxed ${cfg.textClass}`}>{item.text}</p>
                </div>
              );
            })}
          </div>
          <p className="mt-3 text-xs text-gray-400">
            Generated {brief.generatedAt} · <span className="text-indigo-500 hover:text-indigo-700 cursor-pointer transition-colors">Refresh</span>
          </p>
        </div>
      )}
    </div>
  );
}
