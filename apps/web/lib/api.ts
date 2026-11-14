import type {
  WQItem,
  WQMode,
  WQStage,
  WQPriority,
  WQHealth,
  WQWaitingOn,
  WQCargoProfile,
} from "./mock-work-queue";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export interface Customer {
  id: number;
  name: string;
  code: string;
  contact: string | null;
  email: string | null;
  phone: string | null;
  address: string | null;
  account_manager: string | null;
}

export interface ShipmentAssignmentInfo {
  id: number;
  employee_id: number;
  employee_name: string;
  status: string;
}

export interface Shipment {
  id: number;
  job_id: number;
  reference_no: string;
  status: string;
  mode: string;
  origin: string;
  destination: string;
  etd: string | null;
  eta: string | null;
  carrier: string | null;
  vessel: string | null;
  voyage_no: string | null;
  bl: string | null;
  container_count: number;
  container_type: string | null;
  weight: string | null;
  volume: string | null;
  commodity: string | null;
  incoterm: string | null;
  created_at: string;
  customer: Customer;
  assignments?: ShipmentAssignmentInfo[];
  customs?: {
    id: number;
    filing_type: string;
    document_number: string | null;
    filing_date: string | null;
    port_code: string;
    customs_house: string | null;
    status: string;
    assessable_value: number | null;
    duty_amount: number | null;
    duty_paid_at: string | null;
    out_of_charge_at: string | null;
    remarks: string | null;
  } | null;
  documents?: Array<{
    id: string;
    name: string;
    type: string;
    status: "Received" | "Pending" | "Approved" | "Rejected";
    uploadedBy: string;
    uploadedAt: string;
    size: string;
  }>;
  timeline?: Array<{
    id: string;
    date: string;
    time: string;
    event: string;
    location: string;
    description: string;
  }>;
  containers?: Array<{
    id: string;
    container_number: string;
    seal_number: string;
    container_type: string;
    free_days: number;
    discharge_date: string | null;
    last_free_date: string | null;
    status: string;
    daily_rate: number;
    return_depot: string;
  }>;
  financials?: {
    total_revenue: number;
    total_cost: number;
    gross_profit: number;
    margin_percentage: number;
    invoices: Array<{
      id: string;
      invoice_number: string;
      amount: number;
      currency: string;
      status: string;
      due_date: string;
    }>;
    charges: Array<{
      id: string;
      category: string;
      description: string;
      buy_amount: number;
      sell_amount: number;
      currency: string;
      is_disbursement: boolean;
    }>;
  };
}

export interface ShipmentListItem {
  id: number;
  job_id: number;
  reference_no: string;
  status: string;
  mode: string;
  origin: string;
  destination: string;
  etd: string | null;
  eta: string | null;
  carrier: string | null;
  vessel: string | null;
  voyage_no: string | null;
  bl: string | null;
  container_count: number;
  container_type: string | null;
  weight: string | null;
  volume: string | null;
  commodity: string | null;
  incoterm: string | null;
  created_at: string;
  cargo_profile?: string;
  customer: {
    id: number;
    name: string;
    code: string;
  } | null;
  assignments?: ShipmentAssignmentInfo[];
}

export async function getShipment(id: number): Promise<Shipment | null> {
  try {
    const response = await fetch(`${API_BASE_URL}/shipments/${id}`, {
      cache: "no-store",
    });

    if (!response.ok) {
      console.warn(`Shipment ${id} fetch returned status ${response.status}`);
      return null;
    }

    return (await response.json()) as Shipment;
  } catch (err) {
    console.warn(`Failed to fetch shipment ${id} from API:`, err);
    return null;
  }
}

export async function getShipments(): Promise<ShipmentListItem[]> {
  try {
    const response = await fetch(`${API_BASE_URL}/shipments`, {
      cache: "no-store",
    });

    if (!response.ok) {
      console.warn(`Shipments fetch returned status ${response.status}`);
      return [];
    }

    const data = await response.json();
    return (data.shipments as ShipmentListItem[]) ?? [];
  } catch (err) {
    console.warn("Failed to fetch shipments from API:", err);
    return [];
  }
}

function getInitials(name: string): string {
  const parts = name.trim().split(" ");
  if (parts.length >= 2) {
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  }
  return (name.slice(0, 2) || "OP").toUpperCase();
}

export function mapShipmentToWQItem(s: ShipmentListItem): WQItem {
  const firstAssignee = s.assignments && s.assignments.length > 0 ? s.assignments[0] : null;
  const assigneeName = firstAssignee ? firstAssignee.employee_name : "Unassigned";

  // Calculate days until ETA
  let daysUntilDue = 5;
  let dueDateStr = "In 5 days";
  if (s.eta) {
    const etaDate = new Date(s.eta);
    if (!isNaN(etaDate.getTime())) {
      const diffMs = etaDate.getTime() - Date.now();
      daysUntilDue = Math.round(diffMs / (1000 * 60 * 60 * 24));
      dueDateStr = etaDate.toLocaleDateString("en-US", { month: "short", day: "numeric" });
    }
  }

  // Derive health
  let health: WQHealth = "On Track";
  if (daysUntilDue < 0) health = "Delayed";
  else if (daysUntilDue <= 2) health = "Critical";
  else if (daysUntilDue <= 4) health = "At Risk";

  // Determine stage
  const validStages: WQStage[] = [
    "Booking Confirmed",
    "Cargo Received",
    "Export Customs",
    "In Transit",
    "At Port",
    "Import Customs",
    "Out for Delivery",
    "Delivered",
  ];
  const stage: WQStage = validStages.includes(s.status as WQStage)
    ? (s.status as WQStage)
    : "Booking Confirmed";

  const validModes: WQMode[] = ["Ocean FCL", "Ocean LCL", "Air", "Road"];
  const mode: WQMode = validModes.includes(s.mode as WQMode)
    ? (s.mode as WQMode)
    : "Ocean FCL";

  const validCargo: WQCargoProfile[] = [
    "Standard",
    "Dangerous Goods",
    "Reefer",
    "Out of Gauge",
    "High Value",
    "Perishable",
    "Live Animals",
  ];
  const cargoProfile: WQCargoProfile =
    s.cargo_profile && validCargo.includes(s.cargo_profile as WQCargoProfile)
      ? (s.cargo_profile as WQCargoProfile)
      : "Standard";

  const priority: WQPriority =
    health === "Critical" || health === "Delayed"
      ? "High"
      : health === "At Risk"
      ? "Medium"
      : "Low";

  return {
    id: String(s.id),
    referenceNo: s.reference_no,
    customer: s.customer?.name ?? "Customer",
    origin: s.origin,
    destination: s.destination,
    mode,
    stage,
    priority,
    health,
    healthScore: health === "On Track" ? 92 : health === "At Risk" ? 68 : 42,
    dueDate: dueDateStr,
    daysUntilDue,
    assignee: {
      name: assigneeName,
      initials: getInitials(assigneeName),
    },
    nextActionVerb:
      stage === "Booking Confirmed"
        ? "Verify SI Submission"
        : stage === "Export Customs"
        ? "Check Shipping Bill"
        : stage === "In Transit"
        ? "Monitor Vessel AIS"
        : "Prepare Arrival Notice",
    nextActionDetail: s.carrier ? `Carrier: ${s.carrier} · B/L: ${s.bl || "Pending"}` : "Verify carrier booking confirmation",
    waitingOn: (firstAssignee ? "No One" : "Customer") as WQWaitingOn,
    cargoProfile,
    completionPct: stage === "Delivered" ? 100 : stage === "In Transit" ? 60 : 25,
  };
}
