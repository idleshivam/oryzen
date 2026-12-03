import { SectionCard, Badge } from "./ui";

export interface InvoiceItem {
  id: string;
  invoice_number: string;
  amount: number;
  currency: string;
  status: string;
  due_date: string;
}

export interface ChargeItem {
  id: string;
  category: string;
  description: string;
  buy_amount: number;
  cost_amount?: number;
  sell_amount: number;
  currency: string;
  is_disbursement: boolean;
  taxable?: boolean;
  tax_rate_percent?: number;
  tax_amount?: number;
}

export interface FinancialsData {
  total_revenue: number;
  total_cost: number;
  gross_profit: number;
  margin_percentage: number;
  tax_collected?: number;
  invoices: InvoiceItem[];
  charges: ChargeItem[];
}

interface Props {
  financials?: FinancialsData;
}

const defaultFinancials: FinancialsData = {
  total_revenue: 4250.0,
  total_cost: 3450.0,
  gross_profit: 800.0,
  margin_percentage: 18.8,
  invoices: [
    {
      id: "1",
      invoice_number: "INV-2024-00109",
      amount: 4250.0,
      currency: "USD",
      status: "Issued",
      due_date: "2026-11-30",
    },
  ],
  charges: [
    {
      id: "1",
      category: "Freight",
      description: "Ocean Freight 2x40HC (FCL)",
      buy_amount: 2800.0,
      sell_amount: 3400.0,
      currency: "USD",
      is_disbursement: false,
    },
    {
      id: "2",
      category: "Destination Port",
      description: "Terminal Handling Charges (THC)",
      buy_amount: 350.0,
      sell_amount: 450.0,
      currency: "USD",
      is_disbursement: false,
    },
    {
      id: "3",
      category: "Customs Clearance",
      description: "CHA Clearance & Documentation",
      buy_amount: 150.0,
      sell_amount: 250.0,
      currency: "USD",
      is_disbursement: false,
    },
    {
      id: "4",
      category: "Transport",
      description: "CFS to Consignee Delivery",
      buy_amount: 150.0,
      sell_amount: 150.0,
      currency: "USD",
      is_disbursement: true,
    },
  ],
};

export function FinancialsCard({ financials }: Props) {
  const data = financials && financials.charges.length > 0 ? financials : defaultFinancials;

  return (
    <SectionCard
      title="Financials & Billing"
      icon={<span>💵</span>}
      action={
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-500">Margin:</span>
          <span className="text-xs font-bold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
            {data.margin_percentage}%
          </span>
        </div>
      }
    >
      {/* Financial KPI bar */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
        <div className="p-3 bg-gray-50 border border-gray-100 rounded-xl text-center">
          <p className="text-[11px] font-medium text-gray-400 uppercase tracking-wider">Revenue</p>
          <p className="text-base font-bold text-gray-900 mt-0.5">
            ${data.total_revenue.toLocaleString()}
          </p>
        </div>
        <div className="p-3 bg-gray-50 border border-gray-100 rounded-xl text-center">
          <p className="text-[11px] font-medium text-gray-400 uppercase tracking-wider">Cost</p>
          <p className="text-base font-bold text-gray-900 mt-0.5">
            ${data.total_cost.toLocaleString()}
          </p>
        </div>
        <div className="p-3 bg-amber-50/60 border border-amber-100 rounded-xl text-center">
          <p className="text-[11px] font-medium text-amber-700 uppercase tracking-wider">Tax</p>
          <p className="text-base font-bold text-amber-700 mt-0.5">
            ${(data.tax_collected ?? 0).toLocaleString()}
          </p>
        </div>
        <div className="p-3 bg-emerald-50/60 border border-emerald-100 rounded-xl text-center">
          <p className="text-[11px] font-medium text-emerald-700 uppercase tracking-wider">Profit</p>
          <p className="text-base font-bold text-emerald-700 mt-0.5">
            +${data.gross_profit.toLocaleString()}
          </p>
        </div>
      </div>

      {/* Charge Breakdown Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-gray-100 text-gray-400 font-semibold uppercase text-[10px] tracking-wider">
              <th className="pb-2">Description</th>
              <th className="pb-2 text-right">Cost</th>
              <th className="pb-2 text-right">Sell</th>
              <th className="pb-2 text-right">Tax</th>
              <th className="pb-2 text-right">Net</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-50">
            {data.charges.map((ch) => {
              const costAmount = ch.cost_amount ?? ch.buy_amount;
              const taxAmount = ch.tax_amount ?? 0;
              const diff = ch.sell_amount - costAmount;
              return (
                <tr key={ch.id} className="hover:bg-gray-50/50">
                  <td className="py-2.5">
                    <span className="font-medium text-gray-800 block truncate">{ch.description}</span>
                    <span className="text-[10px] text-gray-400">
                      {ch.category} · {ch.is_disbursement
                        ? "Pass-through · no markup/tax"
                        : (ch.taxable ?? !ch.is_disbursement)
                        ? `Taxable service · ${ch.tax_rate_percent ?? 0}%`
                        : "Non-taxable service"}
                    </span>
                  </td>
                  <td className="py-2.5 text-right font-mono text-gray-500">
                    ${costAmount.toFixed(2)}
                  </td>
                  <td className="py-2.5 text-right font-mono font-medium text-gray-800">
                    ${ch.sell_amount.toFixed(2)}
                  </td>
                  <td className="py-2.5 text-right font-mono text-gray-500">
                    ${taxAmount.toFixed(2)}
                  </td>
                  <td className="py-2.5 text-right font-mono font-semibold text-emerald-600">
                    +${diff.toFixed(2)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Invoices */}
      {data.invoices && data.invoices.length > 0 && (
        <div className="mt-4 pt-3 border-t border-gray-100">
          <p className="text-[11px] font-semibold text-gray-400 uppercase tracking-wider mb-2">
            Invoices
          </p>
          <div className="space-y-2">
            {data.invoices.map((inv) => (
              <div
                key={inv.id}
                className="flex items-center justify-between p-2.5 bg-gray-50 rounded-lg text-xs"
              >
                <div className="flex items-center gap-2">
                  <span className="font-mono font-semibold text-gray-800">{inv.invoice_number}</span>
                  <Badge
                    label={inv.status}
                    variant={inv.status === "Paid" ? "green" : inv.status === "Issued" ? "blue" : "gray"}
                  />
                </div>
                <div className="text-right">
                  <span className="font-bold text-gray-900 font-mono">
                    ${inv.amount.toLocaleString()}
                  </span>
                  <span className="text-[10px] text-gray-400 block">Due {inv.due_date}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </SectionCard>
  );
}

