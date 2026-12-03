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

export interface CustomsChecklist {
  direction: "Import" | "Export";
  ready: boolean;
  required_documents: Array<{
    doc_type: string;
    status: "Missing" | "Received" | "Rejected" | "Verified";
    document_id: number | null;
  }>;
  missing_documents: string[];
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
    tariff_country: string;
    document_number: string | null;
    filing_date: string | null;
    port_code: string;
    customs_house: string | null;
    status: string;
    assessable_value: number | null;
    duty_amount: number | null;
    estimated_duty_amount: number;
    duties_matched: boolean;
    duty_line_items: Array<{
      id: number;
      hs_code: string;
      description: string;
      assessable_value: number;
      bcd_amount: number;
      gst_amount: number;
      cess_amount: number;
      total_duty: number;
    }>;
    duty_paid_at: string | null;
    out_of_charge_at: string | null;
    remarks: string | null;
  } | null;
  customs_checklist?: CustomsChecklist;
  documents?: Array<{
    id: string;
    name: string;
    type: string;
    status: "Received" | "Pending" | "Approved" | "Verified" | "Rejected";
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
    demurrage_free_until?: string | null;
    daily_demurrage_rate?: number;
    demurrage_penalty_exposure?: number;
    demurrage_escalation?: "CRITICAL" | "WARNING" | null;
    detention_free_days?: number | null;
    detention_free_until?: string | null;
    detention_penalty_exposure?: number;
    detention_escalation?: "CRITICAL" | "WARNING" | null;
    gated_out_date?: string | null;
    empty_return_date?: string | null;
    status: string;
    daily_rate: number;
    daily_detention_rate?: number;
    rate_currency?: string;
    return_depot: string;
  }>;
  financials?: {
    total_revenue: number;
    total_cost: number;
    gross_profit: number;
    margin_percentage: number;
    tax_collected?: number;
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
      cost_amount?: number;
      buy_amount: number;
      sell_amount: number;
      currency: string;
      is_disbursement: boolean;
      taxable?: boolean;
      tax_rate_percent?: number;
      tax_amount?: number;
    }>;
  };
}

export function mapContainerEscalationToWQItem(
  task: ContainerEscalationTask,
  shipment: ShipmentListItem,
): WQItem {
  const item = mapShipmentToWQItem(shipment);
  const dueDate = new Date(task.due_date);
  const daysUntilDue = Math.ceil(
    (dueDate.getTime() - Date.now()) / (1000 * 60 * 60 * 24),
  );
  const severity = task.escalation_level;

  return {
    ...item,
    queueItemId: task.id,
    priority: severity === "CRITICAL" ? "High" : "Medium",
    health: severity === "CRITICAL" ? "Critical" : "At Risk",
    healthScore: severity === "CRITICAL" ? 20 : 50,
    dueDate: dueDate.toLocaleDateString("en-US", { month: "short", day: "numeric" }),
    daysUntilDue,
    nextActionVerb: task.action,
    nextActionDetail: (
      `Container ${task.container_number} · ${task.detail} · Exposure ${task.rate_currency} ${task.penalty_exposure.toFixed(2)} ` +
      `· ${task.rate_currency} ${task.daily_penalty_rate.toFixed(2)}/day`
    ),
    waitingOn: "No One",
    blockerNote: dueDate.getTime() <= Date.now()
      ? "Free time has expired"
      : undefined,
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

export interface ContainerEscalationTask {
  id: string;
  task_type: "demurrage_expiring" | "detention_expiring";
  action: string;
  shipment_id: number;
  container_id: number;
  container_number: string;
  escalation_level: "CRITICAL" | "WARNING";
  detail: string;
  due_date: string;
  daily_penalty_rate: number;
  penalty_exposure: number;
  rate_currency: string;
}

export async function getContainerEscalationTasks(): Promise<ContainerEscalationTask[]> {
  try {
    const response = await fetch(`${API_BASE_URL}/work-queue`, {
      cache: "no-store",
    });
    if (!response.ok) {
      console.warn(`Work queue fetch returned status ${response.status}`);
      return [];
    }
    const data = await response.json();
    return (data.tasks as ContainerEscalationTask[]).filter((task) =>
      task.task_type === "demurrage_expiring" ||
      task.task_type === "detention_expiring"
    );
  } catch (err) {
    console.warn("Failed to fetch container escalations from API:", err);
    return [];
  }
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
    "Draft",
    "Booking Confirmed",
    "Cargo Received",
    "Export Customs",
    "Customs Filing Pending",
    "Cleared",
    "Gate-in Pending",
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

export interface PublicTrackingData {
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
  current_location: string | null;
  milestones: Array<{
    stage: string;
    title: string;
    location: string | null;
    occurred_at: string;
  }>;
  containers: Array<{
    container_number: string;
    status: string;
    discharge_date: string | null;
    gated_out_date: string | null;
    empty_return_date: string | null;
  }>;
  customs_documents: Array<{
    name: string;
    doc_type: string;
    file_url: string;
  }>;
}

export async function createTrackingLink(
  shipmentId: number,
  email: string,
  password: string,
  expiresInDays: number,
): Promise<{
  token: string;
  tracking_path: string;
  expires_at: string;
  access_token: string;
}> {
  const loginResponse = await fetch(`${API_BASE_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
    cache: "no-store",
  });
  if (!loginResponse.ok) {
    throw new Error(`Staff sign-in failed (${loginResponse.status})`);
  }
  const session = (await loginResponse.json()) as { access_token: string };
  const response = await fetch(
    `${API_BASE_URL}/shipments/${shipmentId}/tracking-link`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${session.access_token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ expires_in_days: expiresInDays }),
      cache: "no-store",
    },
  );
  if (!response.ok) {
    throw new Error(`Tracking link creation failed (${response.status})`);
  }
  const link = (await response.json()) as {
    token: string;
    tracking_path: string;
    expires_at: string;
  };
  return { ...link, access_token: session.access_token };
}

export async function revokeTrackingLink(
  shipmentId: number,
  accessToken: string,
): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/shipments/${shipmentId}/tracking-link`,
    {
      method: "DELETE",
      headers: { Authorization: `Bearer ${accessToken}` },
      cache: "no-store",
    },
  );
  if (!response.ok) {
    throw new Error(`Tracking link revocation failed (${response.status})`);
  }
}

export async function getPublicTracking(
  token: string,
): Promise<PublicTrackingData | null> {
  const response = await fetch(
    `${API_BASE_URL}/public/tracking/${encodeURIComponent(token)}`,
    { cache: "no-store" },
  );
  if (response.status === 404) return null;
  if (!response.ok) {
    throw new Error(`Tracking request failed with status ${response.status}`);
  }
  return (await response.json()) as PublicTrackingData;
}
