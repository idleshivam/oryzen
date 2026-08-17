// ─── Shared UI Primitives ─────────────────────────────────────────────────────

import React from "react";

// ── Section Card ─────────────────────────────────────────────────────────────
interface SectionCardProps {
  title: string;
  icon?: React.ReactNode;
  action?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}

export function SectionCard({ title, icon, action, children, className = "" }: SectionCardProps) {
  return (
    <div className={`bg-white border border-gray-200 rounded-xl ${className}`}>
      <div className="flex items-center justify-between px-5 py-4 border-b border-gray-100">
        <div className="flex items-center gap-2">
          {icon && <span className="text-gray-400">{icon}</span>}
          <h2 className="text-sm font-semibold text-gray-800 tracking-wide">{title}</h2>
        </div>
        {action && <div>{action}</div>}
      </div>
      <div className="p-5">{children}</div>
    </div>
  );
}

// ── Label + Value pair ────────────────────────────────────────────────────────
interface FieldProps {
  label: string;
  value?: string | number | React.ReactNode;
  className?: string;
}

export function Field({ label, value, className = "" }: FieldProps) {
  return (
    <div className={`flex flex-col gap-0.5 ${className}`}>
      <span className="text-xs text-gray-400 font-medium uppercase tracking-wider">{label}</span>
      <span className="text-sm text-gray-800 font-medium">
        {value ?? <span className="text-gray-300">—</span>}
      </span>
    </div>
  );
}

// ── Status Badge ──────────────────────────────────────────────────────────────
export type BadgeVariant =
  | "blue"
  | "green"
  | "yellow"
  | "red"
  | "orange"
  | "gray"
  | "indigo"
  | "purple";

const badgeStyles: Record<BadgeVariant, string> = {
  blue:   "bg-blue-50 text-blue-700 ring-1 ring-blue-200",
  green:  "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200",
  yellow: "bg-amber-50 text-amber-700 ring-1 ring-amber-200",
  red:    "bg-red-50 text-red-700 ring-1 ring-red-200",
  orange: "bg-orange-50 text-orange-700 ring-1 ring-orange-200",
  gray:   "bg-gray-100 text-gray-600 ring-1 ring-gray-200",
  indigo: "bg-indigo-50 text-indigo-700 ring-1 ring-indigo-200",
  purple: "bg-purple-50 text-purple-700 ring-1 ring-purple-200",
};

interface BadgeProps {
  label: string;
  variant: BadgeVariant;
  dot?: boolean;
}

export function Badge({ label, variant, dot = false }: BadgeProps) {
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ${badgeStyles[variant]}`}>
      {dot && (
        <span
          className={`h-1.5 w-1.5 rounded-full ${
            variant === "blue" ? "bg-blue-500" :
            variant === "green" ? "bg-emerald-500" :
            variant === "yellow" ? "bg-amber-500" :
            variant === "red" ? "bg-red-500" :
            variant === "orange" ? "bg-orange-500" :
            variant === "indigo" ? "bg-indigo-500" :
            variant === "purple" ? "bg-purple-500" :
            "bg-gray-400"
          }`}
        />
      )}
      {label}
    </span>
  );
}

// ── Avatar ────────────────────────────────────────────────────────────────────
const avatarColors: string[] = [
  "bg-blue-100 text-blue-700",
  "bg-violet-100 text-violet-700",
  "bg-emerald-100 text-emerald-700",
  "bg-amber-100 text-amber-700",
  "bg-rose-100 text-rose-700",
];

interface AvatarProps {
  initials: string;
  size?: "sm" | "md";
}

export function Avatar({ initials, size = "md" }: AvatarProps) {
  const colorIndex = initials.charCodeAt(0) % avatarColors.length;
  const color = avatarColors[colorIndex];
  const sizeClass = size === "sm" ? "h-7 w-7 text-xs" : "h-9 w-9 text-sm";
  return (
    <div className={`flex items-center justify-center rounded-full font-semibold shrink-0 ${sizeClass} ${color}`}>
      {initials}
    </div>
  );
}

// ── Divider ───────────────────────────────────────────────────────────────────
export function Divider() {
  return <hr className="border-gray-100 my-4" />;
}
