import type { ShipmentDocument, DocumentStatus } from "@/lib/mock-shipment";
import { SectionCard, Badge } from "./ui";
import type { BadgeVariant } from "./ui";

const statusVariant: Record<DocumentStatus, BadgeVariant> = {
  Approved: "green",
  Received: "blue",
  Pending:  "yellow",
  Rejected: "red",
};

const typeIcon: Record<string, string> = {
  BL:           "📄",
  Invoice:      "🧾",
  "Packing List": "📦",
  CO:           "🏛️",
  Customs:      "🔍",
  ISF:          "📝",
};

interface Props {
  documents: ShipmentDocument[];
}

export function DocumentsCard({ documents }: Props) {
  const approved = documents.filter((d) => d.status === "Approved").length;

  return (
    <SectionCard
      title="Documents"
      icon={<span>📁</span>}
      action={
        <span className="text-xs text-gray-400">
          {approved}/{documents.length} approved
        </span>
      }
    >
      {/* Progress bar */}
      <div className="mb-4">
        <div className="h-1.5 w-full bg-gray-100 rounded-full overflow-hidden">
          <div
            className="h-full bg-emerald-400 rounded-full transition-all"
            style={{ width: `${(approved / documents.length) * 100}%` }}
          />
        </div>
      </div>

      <div className="space-y-2">
        {documents.map((doc) => (
          <div
            key={doc.id}
            className="flex items-center justify-between py-2.5 px-3 rounded-lg hover:bg-gray-50 transition-colors group"
          >
            <div className="flex items-center gap-3 min-w-0">
              <span className="text-base">{typeIcon[doc.type] ?? "📄"}</span>
              <div className="min-w-0">
                <p className="text-sm font-medium text-gray-800 truncate">{doc.name}</p>
                <p className="text-xs text-gray-400 mt-0.5">
                  {doc.uploadedBy !== "—" ? `${doc.uploadedBy} · ${doc.uploadedAt}` : "Not yet uploaded"}
                  {doc.size !== "—" && ` · ${doc.size}`}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2 shrink-0 ml-3">
              <Badge label={doc.status} variant={statusVariant[doc.status]} />
              {doc.status !== "Pending" && (
                <button className="opacity-0 group-hover:opacity-100 transition-opacity p-1 rounded hover:bg-gray-100 text-gray-400 hover:text-gray-600">
                  <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2M7 10l5 5 5-5M12 15V3" />
                  </svg>
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </SectionCard>
  );
}
