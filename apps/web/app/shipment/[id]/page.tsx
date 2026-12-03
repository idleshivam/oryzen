import { isShipmentStatus, mockShipment } from "@/lib/mock-shipment";
import Link from "next/link";
import { getShipment } from "@/lib/api";

import { ShipmentSummaryCard } from "@/components/shipment/ShipmentSummaryCard";
import { CustomerCard } from "@/components/shipment/CustomerCard";
import { BookingCard } from "@/components/shipment/BookingCard";
import { DocumentsCard } from "@/components/shipment/DocumentsCard";
import { CustomsDutiesCard } from "@/components/shipment/CustomsDutiesCard";
import { TasksCard } from "@/components/shipment/TasksCard";
import { TimelineCard } from "@/components/shipment/TimelineCard";
import { NotesCard } from "@/components/shipment/NotesCard";
import { ContainersCard } from "@/components/shipment/ContainersCard";
import { FinancialsCard } from "@/components/shipment/FinancialsCard";
import { TrackingLinkControl } from "@/components/shipment/TrackingLinkControl";

export const metadata = {
  title: "Shipment — Oryzen",
  description: "Shipment workspace with full tracking, documents, and tasks.",
};

export default async function ShipmentWorkspacePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  const shipment = await getShipment(Number(id));

  const summary = shipment
    ? {
        ...mockShipment.summary,
        id: String(shipment.id),
        referenceNo: shipment.reference_no,
        status: isShipmentStatus(shipment.status)
          ? shipment.status
          : mockShipment.summary.status,
        mode: shipment.mode as typeof mockShipment.summary.mode,
        origin: shipment.origin,
        destination: shipment.destination,
        etd: shipment.etd ?? "—",
        eta: shipment.eta ?? "—",
        carrier: shipment.carrier ?? "—",
        vessel: shipment.vessel ?? "—",
        voyageNo: shipment.voyage_no ?? "—",
        bl: shipment.bl ?? "—",
        containerCount: shipment.container_count,
        containerType: shipment.container_type ?? "—",
        weight: shipment.weight ?? "—",
        volume: shipment.volume ?? "—",
        commodity: shipment.commodity ?? "—",
        incoterm: shipment.incoterm ?? "—",
      }
    : {
        ...mockShipment.summary,
        id,
      };

  const customer = shipment?.customer
    ? {
        name: shipment.customer.name,
        code: shipment.customer.code,
        contact: shipment.customer.contact ?? "—",
        email: shipment.customer.email ?? "—",
        phone: shipment.customer.phone ?? "—",
        address: shipment.customer.address ?? "—",
        accountManager: shipment.customer.account_manager ?? "—",
      }
    : mockShipment.customer;

  const {
    booking,
    tasks,
    notes,
  } = mockShipment;

  const documents = shipment
    ? shipment.documents ?? []
    : mockShipment.documents;

  const timeline = shipment?.timeline && shipment.timeline.length > 0
    ? (shipment.timeline as typeof mockShipment.timeline)
    : mockShipment.timeline;

  return (
    <div className="min-h-screen bg-gray-50">
      {/* ── Top nav bar ──────────────────────────────────────────────────── */}
      <header className="sticky top-0 z-30 bg-white border-b border-gray-200">
        <div className="max-w-screen-xl mx-auto px-6 h-14 flex items-center justify-between gap-4">
          {/* Left: breadcrumb */}
          <nav className="flex items-center gap-1.5 text-sm text-gray-400 min-w-0">
            <Link
              href="/"
              className="font-semibold text-gray-800 hover:text-blue-600 transition-colors"
            >
              Oryzen
            </Link>

            <span>/</span>

            <Link
              href="/"
              className="hover:text-gray-600 transition-colors"
            >
              Work Queue
            </Link>

            <span>/</span>

            <span className="text-gray-800 font-medium truncate">
              {summary.referenceNo}
            </span>
          </nav>

          {/* Right: actions */}
          <div className="flex items-center gap-2 shrink-0">
            {shipment && <TrackingLinkControl shipmentId={shipment.id} />}
            <button className="inline-flex items-center gap-1.5 rounded-lg border border-gray-200 bg-white px-3 py-1.5 text-xs font-semibold text-gray-600 hover:bg-gray-50 transition-colors">
              <svg
                className="h-3.5 w-3.5"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2}
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M12 4v16m8-8H4"
                />
              </svg>
              Add Task
            </button>

            <button className="inline-flex items-center gap-1.5 rounded-lg border border-gray-200 bg-white px-3 py-1.5 text-xs font-semibold text-gray-600 hover:bg-gray-50 transition-colors">
              <svg
                className="h-3.5 w-3.5"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2}
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2M7 10l5 5 5-5M12 15V3"
                />
              </svg>
              Export
            </button>

            <button className="inline-flex items-center gap-1.5 rounded-lg bg-gray-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-gray-700 transition-colors">
              <svg
                className="h-3.5 w-3.5"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2}
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M5 12h14M12 5l7 7-7 7"
                />
              </svg>
              Update Status
            </button>
          </div>
        </div>
      </header>

      {/* ── Page body ─────────────────────────────────────────────────────── */}
      <main className="max-w-screen-xl mx-auto px-6 py-6 space-y-6">

        {/* Row 1: Real shipment data */}
        <ShipmentSummaryCard summary={summary} />

        {/* Row 2: Real customer + mock booking */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <CustomerCard customer={customer} />
          <BookingCard booking={booking} />
        </div>

        {/* Row 3: Documents + tasks */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <DocumentsCard
            documents={documents}
            checklist={shipment?.customs_checklist}
          />
          <TasksCard tasks={tasks} />
        </div>

        {/* Row 4: Containers & D&D Free Time + Financials */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <ContainersCard containers={shipment?.containers} />
          <FinancialsCard financials={shipment?.financials} />
          <CustomsDutiesCard customs={shipment?.customs} />
        </div>

        {/* Row 5: Timeline + notes */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 pb-8">
          <TimelineCard events={timeline} />
          <NotesCard notes={notes} />
        </div>

      </main>
    </div>
  );
}