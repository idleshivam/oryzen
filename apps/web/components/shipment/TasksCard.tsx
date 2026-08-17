import type { Task, TaskStatus, TaskPriority } from "@/lib/mock-shipment";
import { SectionCard, Badge, Avatar } from "./ui";
import type { BadgeVariant } from "./ui";

const statusVariant: Record<TaskStatus, BadgeVariant> = {
  Done:        "green",
  "In Progress": "blue",
  Pending:     "gray",
  Blocked:     "red",
};

const priorityVariant: Record<TaskPriority, BadgeVariant> = {
  High:   "red",
  Medium: "orange",
  Low:    "gray",
};

// Extract initials from full name
function initials(name: string) {
  return name
    .split(" ")
    .map((n) => n[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
}

interface Props {
  tasks: Task[];
}

export function TasksCard({ tasks }: Props) {
  const done = tasks.filter((t) => t.status === "Done").length;

  return (
    <SectionCard
      title="Tasks"
      icon={<span>✅</span>}
      action={
        <span className="text-xs text-gray-400">
          {done}/{tasks.length} completed
        </span>
      }
    >
      <div className="space-y-1">
        {tasks.map((task) => (
          <div
            key={task.id}
            className={`flex items-center gap-3 py-2.5 px-3 rounded-lg transition-colors hover:bg-gray-50 ${
              task.status === "Done" ? "opacity-60" : ""
            }`}
          >
            {/* Checkbox indicator */}
            <div
              className={`h-4 w-4 rounded shrink-0 border-2 flex items-center justify-center ${
                task.status === "Done"
                  ? "bg-emerald-500 border-emerald-500"
                  : task.status === "Blocked"
                  ? "border-red-300"
                  : "border-gray-300"
              }`}
            >
              {task.status === "Done" && (
                <svg className="h-2.5 w-2.5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                </svg>
              )}
            </div>

            {/* Title + meta */}
            <div className="flex-1 min-w-0">
              <p
                className={`text-sm font-medium truncate ${
                  task.status === "Done" ? "line-through text-gray-400" : "text-gray-800"
                }`}
              >
                {task.title}
              </p>
              <p className="text-xs text-gray-400 mt-0.5">Due {task.dueDate}</p>
            </div>

            {/* Assignee + badges */}
            <div className="flex items-center gap-2 shrink-0">
              <Badge label={task.priority} variant={priorityVariant[task.priority]} />
              <Badge label={task.status} variant={statusVariant[task.status]} />
              <Avatar initials={initials(task.assignee)} size="sm" />
            </div>
          </div>
        ))}
      </div>
    </SectionCard>
  );
}
