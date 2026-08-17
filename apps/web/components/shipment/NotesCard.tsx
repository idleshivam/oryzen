import type { Note } from "@/lib/mock-shipment";
import { SectionCard, Avatar } from "./ui";

interface Props {
  notes: Note[];
}

export function NotesCard({ notes }: Props) {
  const sorted = [...notes].sort((a, b) => (b.isPinned ? 1 : 0) - (a.isPinned ? 1 : 0));

  return (
    <SectionCard
      title="Notes"
      icon={<span>📝</span>}
      action={
        <button className="inline-flex items-center gap-1.5 rounded-lg bg-gray-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-gray-700 transition-colors">
          <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
          </svg>
          Add Note
        </button>
      }
    >
      <div className="space-y-3">
        {sorted.map((note) => (
          <div
            key={note.id}
            className={`rounded-xl p-4 ${
              note.isPinned
                ? "bg-amber-50 border border-amber-100"
                : "bg-gray-50 border border-gray-100"
            }`}
          >
            <div className="flex items-start gap-3">
              <Avatar initials={note.initials} size="sm" />
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-gray-800">{note.author}</span>
                    {note.isPinned && (
                      <span className="inline-flex items-center gap-1 text-amber-600 text-xs font-medium">
                        📌 Pinned
                      </span>
                    )}
                  </div>
                  <span className="text-xs text-gray-400 shrink-0">{note.date}</span>
                </div>
                <p className="mt-1.5 text-sm text-gray-600 leading-relaxed">{note.content}</p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </SectionCard>
  );
}
