import type { Customer } from "@/lib/mock-shipment";
import { SectionCard, Field } from "./ui";

interface Props {
  customer: Customer;
}

export function CustomerCard({ customer }: Props) {
  return (
    <SectionCard title="Customer" icon={<span>🏢</span>}>
      <div className="flex items-start gap-4 mb-4">
        <div className="h-10 w-10 rounded-lg bg-indigo-50 border border-indigo-100 flex items-center justify-center text-indigo-700 font-bold text-sm shrink-0">
          {customer.code.slice(0, 2)}
        </div>
        <div>
          <p className="text-sm font-semibold text-gray-900">{customer.name}</p>
          <p className="text-xs text-gray-400 mt-0.5">{customer.code}</p>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-x-6 gap-y-4">
        <Field label="Contact Person" value={customer.contact} />
        <Field label="Account Manager" value={customer.accountManager} />
        <Field label="Email" value={customer.email} />
        <Field label="Phone" value={customer.phone} />
        <Field label="Address" value={customer.address} className="col-span-2" />
      </div>
    </SectionCard>
  );
}
