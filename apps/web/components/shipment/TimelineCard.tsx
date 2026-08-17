import type { TimelineEvent } from "@/lib/mock-shipment";
import { SectionCard } from "./ui";

interface Props {
  events: TimelineEvent[];
}

export function TimelineCard({ events }: Props) {
  return (
    <SectionCard title="Timeline" icon={<span>🗺️</span>}>
      <div className="relative">
        {/* Vertical line */}
        <div className="absolute left-4 top-0 bottom-0 w-px bg-gray-100" />

        <div className="space-y-0">
          {events.map((event, idx) => (
            <div key={event.id} className="relative flex gap-4 pb-6 last:pb-0">
              {/* Node */}
              <div className="relative z-10 flex items-start pt-0.5">
                <div
                  className={`h-8 w-8 rounded-full border-2 flex items-center justify-center shrink-0 transition-all ${
                    event.isCompleted
                      ? "bg-emerald-500 border-emerald-500"
                      : event.isCurrent
                      ? "bg-blue-500 border-blue-500 shadow-md shadow-blue-200"
                      : "bg-white border-gray-200"
                  }`}
                >
                  {event.isCompleted ? (
                    <svg className="h-4 w-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                    </svg>
                  ) : event.isCurrent ? (
                    <span className="h-2 w-2 rounded-full bg-white animate-pulse" />
                  ) : (
                    <span className="h-2 w-2 rounded-full bg-gray-200" />
                  )}
                </div>
              </div>

              {/* Content */}
              <div className="flex-1 min-w-0 pt-1">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p
                      className={`text-sm font-semibold ${
                        event.isCompleted
                          ? "text-gray-700"
                          : event.isCurrent
                          ? "text-blue-700"
                          : "text-gray-400"
                      }`}
                    >
                      {event.event}
                      {event.isCurrent && (
                        <span className="ml-2 inline-flex items-center rounded-full bg-blue-50 px-2 py-0.5 text-xs font-semibold text-blue-600 ring-1 ring-blue-200">
                          Current
                        </span>
                      )}
                    </p>
                    <p className="text-xs text-gray-400 mt-0.5">{event.location}</p>
                  </div>
                  <div className="text-right shrink-0">
                    <p className={`text-xs font-medium ${event.isCompleted ? "text-gray-500" : "text-gray-300"}`}>
                      {event.date}
                    </p>
                    {event.time !== "—" && (
                      <p className="text-xs text-gray-400">{event.time}</p>
                    )}
                  </div>
                </div>
                {event.description && (
                  <p className="mt-1.5 text-xs text-gray-400 leading-relaxed pr-4">
                    {event.description}
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </SectionCard>
  );
}
