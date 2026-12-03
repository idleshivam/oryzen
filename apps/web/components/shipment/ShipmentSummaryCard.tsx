import type { ShipmentSummary as ShipmentSummaryType } from "@/lib/mock-shipment";
import { SectionCard, Field, Badge } from "./ui";
import type { BadgeVariant } from "./ui";

const statusVariant: Record<string, BadgeVariant> = {
  "Draft": "gray",
  "Booking Confirmed": "indigo",
  "Cargo Received": "blue",
  "Export Customs": "orange",
  "Customs Filing Pending": "orange",
  "Cleared": "green",
  "Gate-in Pending": "purple",
  "In Transit": "blue",
  "At Port": "purple",
  "Import Customs": "orange",
  "Out for Delivery": "blue",
  "Customs Clearance": "orange",
  "Delivered": "green",
  "Delayed": "red",
};

const modeIcon = {
  "Ocean FCL": "🚢",
  "Ocean LCL": "🚢",
  "Air": "✈️",
  "Road": "🚛",
};

interface Props {
  summary: ShipmentSummaryType;
}

export function ShipmentSummaryCard({ summary }: Props) {
  return (
    <SectionCard
      title="Shipment Summary"
      icon={<span>{modeIcon[summary.mode]}</span>}
      action={
        <Badge
          label={summary.status}
          variant={statusVariant[summary.status] ?? "gray"}
          dot
        />
      }
    >
      {/* Route row */}
      <div className="flex items-center gap-3 mb-5">
        <div className="text-center">
          <p className="text-lg font-bold text-gray-900">{summary.origin}</p>
          <p className="text-xs text-gray-400 mt-0.5">Origin</p>
        </div>
        <div className="flex-1 flex items-center gap-1">
          <div className="h-px flex-1 bg-gray-200" />
          <span className="text-gray-300 text-sm">›</span>
          <div className="h-px flex-1 bg-gray-200" />
        </div>
        <div className="text-center">
          <p className="text-lg font-bold text-gray-900">{summary.destination}</p>
          <p className="text-xs text-gray-400 mt-0.5">Destination</p>
        </div>
      </div>

      {/* Fields grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-x-6 gap-y-4">
        <Field label="Reference No." value={summary.referenceNo} />
        <Field label="Mode" value={summary.mode} />
        <Field label="Incoterm" value={summary.incoterm} />
        <Field label="Commodity" value={summary.commodity} />
        <Field label="ETD" value={summary.etd} />
        <Field label="ETA" value={summary.eta} />
        <Field label="Carrier" value={summary.carrier} />
        <Field label="Vessel" value={summary.vessel} />
        <Field label="Voyage No." value={summary.voyageNo} />
        <Field label="B/L Number" value={summary.bl} />
        <Field
          label="Containers"
          value={`${summary.containerCount} × ${summary.containerType}`}
        />
        <Field label="Weight / Volume" value={`${summary.weight} / ${summary.volume}`} />
      </div>
    </SectionCard>
  );
}
