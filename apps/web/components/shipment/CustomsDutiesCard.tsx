import type { Shipment } from "@/lib/api";
import { Badge, SectionCard } from "./ui";

interface Props {
  customs: Shipment["customs"];
}

export function CustomsDutiesCard({ customs }: Props) {
  const hasCalculation = (customs?.duty_line_items.length ?? 0) > 0;

  return (
    <SectionCard title="Customs Duties" icon={<span>🧮</span>}>
      {!customs ? (
        <p className="text-sm text-gray-400">
          Add a customs clearance record to calculate duties.
        </p>
      ) : (
        <>
          <div className="mb-3 flex items-center justify-between">
            <span className="text-xs text-gray-500">
              Tariff jurisdiction: {customs.tariff_country}
            </span>
            <Badge
              label={
                !hasCalculation
                  ? "Not calculated"
                  : customs.duties_matched
                    ? "Challan matched"
                    : "Review challan"
              }
              variant={
                !hasCalculation
                  ? "yellow"
                  : customs.duties_matched
                    ? "green"
                    : "red"
              }
            />
          </div>
          <div className="grid grid-cols-2 gap-3 rounded-lg bg-gray-50 p-3 text-xs">
            <div>
              <p className="text-gray-400">Calculated</p>
              <p className="mt-1 font-semibold text-gray-800">
                {customs.estimated_duty_amount.toFixed(2)}
              </p>
            </div>
            <div>
              <p className="text-gray-400">Challan</p>
              <p className="mt-1 font-semibold text-gray-800">
                {customs.duty_amount?.toFixed(2) ?? "—"}
              </p>
            </div>
          </div>
          <div className="mt-3 space-y-2">
            {customs.duty_line_items.map((line) => (
              <div
                key={line.id}
                className="flex items-start justify-between gap-3 text-xs"
              >
                <div className="min-w-0">
                  <p className="font-medium text-gray-700">
                    HS {line.hs_code} · {line.description}
                  </p>
                  <p className="mt-0.5 text-gray-400">
                    BCD {line.bcd_amount.toFixed(2)} · GST{" "}
                    {line.gst_amount.toFixed(2)} · Cess{" "}
                    {line.cess_amount.toFixed(2)}
                  </p>
                </div>
                <span className="shrink-0 font-semibold text-gray-700">
                  {line.total_duty.toFixed(2)}
                </span>
              </div>
            ))}
            {!hasCalculation && (
              <p className="text-xs text-gray-400">
                Add HS-coded line items and a Customs Challan to verify the total.
              </p>
            )}
          </div>
        </>
      )}
    </SectionCard>
  );
}
