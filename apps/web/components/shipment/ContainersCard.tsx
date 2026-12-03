import { SectionCard, Badge } from "./ui";

export interface ContainerItem {
  id: string;
  container_number: string;
  seal_number: string;
  container_type: string;
  free_days: number;
  discharge_date: string | null;
  last_free_date: string | null;
  status: string;
  daily_rate: number;
  return_depot: string;
}

interface Props {
  containers?: ContainerItem[];
}

const defaultContainers: ContainerItem[] = [
  {
    id: "1",
    container_number: "MSKU-9821453",
    seal_number: "ML-IN-90812",
    container_type: "40HC",
    free_days: 14,
    discharge_date: "2026-11-10",
    last_free_date: "2026-11-24",
    status: "Gated Out to CFS",
    daily_rate: 150.0,
    return_depot: "Maersk Inland Depot, Nhava Sheva",
  },
  {
    id: "2",
    container_number: "MSKU-9821469",
    seal_number: "ML-IN-90813",
    container_type: "40HC",
    free_days: 14,
    discharge_date: "2026-11-10",
    last_free_date: "2026-11-24",
    status: "Gated Out to CFS",
    daily_rate: 150.0,
    return_depot: "Maersk Inland Depot, Nhava Sheva",
  },
];

export function ContainersCard({ containers }: Props) {
  const items = containers && containers.length > 0 ? containers : defaultContainers;

  return (
    <SectionCard
      title="Containers & Demurrage Free Time"
      icon={<span>📦</span>}
      action={
        <span className="text-xs font-semibold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-md border border-emerald-200">
          {items.length} Container{items.length > 1 ? "s" : ""}
        </span>
      }
    >
      <div className="space-y-3">
        {items.map((c) => {
          // Calculate remaining free days
          let daysLeft: number | null = null;
          let isAtRisk = false;
          if (c.last_free_date) {
            const freeUntil = new Date(c.last_free_date);
            const today = new Date();
            const diffMs = freeUntil.getTime() - today.getTime();
            daysLeft = Math.ceil(diffMs / (1000 * 60 * 60 * 24));
            if (daysLeft <= 3) isAtRisk = true;
          }

          return (
            <div
              key={c.id}
              className="p-3.5 rounded-xl border border-gray-100 bg-gray-50/60 hover:bg-white hover:border-gray-200 hover:shadow-xs transition-all"
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-sm font-bold text-gray-900">
                    {c.container_number}
                  </span>
                  <span className="text-xs px-2 py-0.5 rounded bg-gray-200 text-gray-700 font-medium">
                    {c.container_type}
                  </span>
                </div>
                <Badge
                  label={c.status}
                  variant={isAtRisk ? "red" : c.status.includes("Returned") ? "green" : "blue"}
                />
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-3 pt-3 border-t border-gray-100 text-xs">
                <div>
                  <span className="text-gray-400 block text-[11px]">Seal No.</span>
                  <span className="font-medium text-gray-700">{c.seal_number || "—"}</span>
                </div>
                <div>
                  <span className="text-gray-400 block text-[11px]">Discharged</span>
                  <span className="font-medium text-gray-700">{c.discharge_date || "—"}</span>
                </div>
                <div>
                  <span className="text-gray-400 block text-[11px]">Last Free Day</span>
                  <span className={`font-semibold ${isAtRisk ? "text-red-600" : "text-gray-900"}`}>
                    {c.last_free_date || "—"}
                  </span>
                </div>
                <div>
                  <span className="text-gray-400 block text-[11px]">Free Days Left</span>
                  <span
                    className={`font-bold inline-flex items-center gap-1 ${
                      daysLeft !== null && daysLeft <= 2
                        ? "text-red-600"
                        : daysLeft !== null && daysLeft <= 5
                        ? "text-amber-600"
                        : "text-emerald-600"
                    }`}
                  >
                    {daysLeft !== null ? `${daysLeft} days` : `${c.free_days} total`}
                    {isAtRisk && <span className="animate-pulse">⚠️</span>}
                  </span>
                </div>
              </div>

              {c.return_depot && (
                <div className="mt-2 text-[11px] text-gray-500 flex items-center gap-1">
                  <span className="text-gray-400">Return to:</span>
                  <span className="truncate">{c.return_depot}</span>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </SectionCard>
  );
}

