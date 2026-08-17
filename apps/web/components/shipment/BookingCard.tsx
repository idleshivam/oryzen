import type { Booking } from "@/lib/mock-shipment";
import { SectionCard, Field, Badge } from "./ui";

interface Props {
  booking: Booking;
}

export function BookingCard({ booking }: Props) {
  return (
    <SectionCard title="Booking" icon={<span>📋</span>}>
      <div className="flex items-center justify-between mb-4">
        <div>
          <p className="text-xs text-gray-400 uppercase tracking-wider font-medium">Booking No.</p>
          <p className="text-base font-bold text-gray-900 mt-0.5">{booking.bookingNo}</p>
        </div>
        <div className="flex items-center gap-2">
          <Badge
            label={booking.freightTerms}
            variant={booking.freightTerms === "Prepaid" ? "green" : "orange"}
          />
          <span className="text-xs text-gray-400">{booking.bookingDate}</span>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-x-6 gap-y-4">
        <Field label="Shipper" value={booking.shipper} className="col-span-2 sm:col-span-1" />
        <Field label="Consignee" value={booking.consignee} className="col-span-2 sm:col-span-1" />
        <Field label="Notify Party" value={booking.notifyParty} className="col-span-2" />
        <Field label="Port of Loading" value={booking.portOfLoading} />
        <Field label="Port of Discharge" value={booking.portOfDischarge} />
        <Field label="Place of Delivery" value={booking.placeOfDelivery} />
        <Field label="Freight Terms" value={booking.freightTerms} />
      </div>

      {booking.specialInstructions && (
        <div className="mt-4 p-3 bg-amber-50 border border-amber-100 rounded-lg">
          <p className="text-xs font-semibold text-amber-700 mb-1 uppercase tracking-wider">
            Special Instructions
          </p>
          <p className="text-xs text-amber-800 leading-relaxed">{booking.specialInstructions}</p>
        </div>
      )}
    </SectionCard>
  );
}
