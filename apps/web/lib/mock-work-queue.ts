// ─── Work Queue Mock Data ─────────────────────────────────────────────────────
// Used exclusively by the Work Queue landing page during development.

export type WQPriority = "High" | "Medium" | "Low";
export type WQHealth = "On Track" | "At Risk" | "Critical" | "Delayed";
export type WQStage =
  | "Draft"
  | "Booking Confirmed"
  | "Cargo Received"
  | "Export Customs"
  | "Customs Filing Pending"
  | "Cleared"
  | "Gate-in Pending"
  | "In Transit"
  | "At Port"
  | "Import Customs"
  | "Out for Delivery"
  | "Import Customs"
  | "Out for Delivery"
  | "Delivered";

export type WQMode = "Ocean FCL" | "Ocean LCL" | "Air" | "Road";

export type WQWaitingOn =
  | "Customer"
  | "Carrier"
  | "Customs"
  | "Finance"
  | "Warehouse"
  | "Documentation Team"
  | "No One";

export type WQCargoProfile =
  | "Standard"
  | "Dangerous Goods"
  | "Reefer"
  | "Out of Gauge"
  | "High Value"
  | "Perishable"
  | "Live Animals";

export interface WQAssignee {
  name: string;
  initials: string;
}

export interface WQItem {
  id: string;
  queueItemId?: string;
  referenceNo: string;
  customer: string;
  origin: string;
  destination: string;
  mode: WQMode;
  stage: WQStage;
  priority: WQPriority;
  health: WQHealth;
  /** AI-generated health score 0–100 (lower = worse). undefined = not yet scored. */
  healthScore?: number;
  dueDate: string;
  daysUntilDue: number;
  assignee: WQAssignee;
  /** Primary action verb (short, e.g. "Submit ISF Filing") */
  nextActionVerb: string;
  /** Supporting context for the action */
  nextActionDetail: string;
  /** What / who is blocking progress */
  waitingOn: WQWaitingOn;
  /** Short description of the specific blocker, if any */
  blockerNote?: string;
  cargoProfile: WQCargoProfile;
  completionPct: number;
}

// ─── Mock Items ───────────────────────────────────────────────────────────────

export const mockWorkQueue: WQItem[] = [
  // ── HIGH PRIORITY ──────────────────────────────────────────────────────────
  {
    id: "SHP-2024-08741",
    referenceNo: "ORZ-US-2024-08741",
    customer: "Nexus Technologies Inc.",
    origin: "Shanghai, CN",
    destination: "Los Angeles, US",
    mode: "Ocean FCL",
    stage: "In Transit",
    priority: "High",
    health: "At Risk",
    healthScore: 58,
    dueDate: "2024-12-08",
    daysUntilDue: 3,
    assignee: { name: "David Chen", initials: "DC" },
    nextActionVerb: "Submit ISF Filing",
    nextActionDetail: "File with CBP before vessel arrival — deadline in 3 days",
    waitingOn: "Customer",
    blockerNote: "Awaiting HTS codes from Nexus Technologies",
    cargoProfile: "High Value",
    completionPct: 55,
  },
  {
    id: "SHP-2024-09102",
    referenceNo: "ORZ-DE-2024-09102",
    customer: "Helix Pharma GmbH",
    origin: "Frankfurt, DE",
    destination: "Chicago, US",
    mode: "Air",
    stage: "Import Customs",
    priority: "High",
    health: "Critical",
    healthScore: 21,
    dueDate: "2024-12-05",
    daysUntilDue: -1,
    assignee: { name: "Sarah Lopez", initials: "SL" },
    nextActionVerb: "Escalate Customs Hold",
    nextActionDetail: "Contact CBP — consignment past free time, storage charges accruing",
    waitingOn: "Customs",
    blockerNote: "CBP exam ordered — cargo held at O'Hare",
    cargoProfile: "Perishable",
    completionPct: 78,
  },
  {
    id: "SHP-2024-09345",
    referenceNo: "ORZ-JP-2024-09345",
    customer: "Tokai Automotive Ltd.",
    origin: "Nagoya, JP",
    destination: "Detroit, US",
    mode: "Ocean FCL",
    stage: "Cargo Received",
    priority: "High",
    health: "On Track",
    healthScore: 84,
    dueDate: "2024-12-20",
    daysUntilDue: 15,
    assignee: { name: "Marcus Webb", initials: "MW" },
    nextActionVerb: "Confirm VGM Submission",
    nextActionDetail: "Submit verified gross mass to COSCO before 14:00 cut-off today",
    waitingOn: "No One",
    cargoProfile: "Out of Gauge",
    completionPct: 22,
  },
  {
    id: "SHP-2024-09518",
    referenceNo: "ORZ-SG-2024-09518",
    customer: "Pacific Retail Group",
    origin: "Singapore, SG",
    destination: "Rotterdam, NL",
    mode: "Ocean LCL",
    stage: "Export Customs",
    priority: "High",
    health: "At Risk",
    healthScore: 51,
    dueDate: "2024-12-10",
    daysUntilDue: 5,
    assignee: { name: "Priya Sharma", initials: "PS" },
    nextActionVerb: "Obtain Phytosanitary Certificate",
    nextActionDetail: "Certificate required before loading — contact SG AVA authorities",
    waitingOn: "Documentation Team",
    blockerNote: "Certificate not yet issued by SG authorities",
    cargoProfile: "Perishable",
    completionPct: 30,
  },

  // ── MEDIUM PRIORITY ────────────────────────────────────────────────────────
  {
    id: "SHP-2024-07891",
    referenceNo: "ORZ-IN-2024-07891",
    customer: "Indus Textile Mills",
    origin: "Mumbai, IN",
    destination: "Hamburg, DE",
    mode: "Ocean FCL",
    stage: "In Transit",
    priority: "Medium",
    health: "On Track",
    healthScore: 78,
    dueDate: "2024-12-22",
    daysUntilDue: 17,
    assignee: { name: "David Chen", initials: "DC" },
    nextActionVerb: "Send Pre-Arrival Notification",
    nextActionDetail: "Notify Hamburg agent 5 days before ETA as per SLA",
    waitingOn: "No One",
    cargoProfile: "Standard",
    completionPct: 60,
  },
  {
    id: "SHP-2024-08203",
    referenceNo: "ORZ-BR-2024-08203",
    customer: "Amazônia Agro S.A.",
    origin: "São Paulo, BR",
    destination: "Antwerp, BE",
    mode: "Ocean FCL",
    stage: "Booking Confirmed",
    priority: "Medium",
    health: "On Track",
    healthScore: 91,
    dueDate: "2025-01-15",
    daysUntilDue: 41,
    assignee: { name: "Sarah Lopez", initials: "SL" },
    nextActionVerb: "Book CFS Slot",
    nextActionDetail: "Coordinate cargo stuffing at São Paulo CFS — capacity limited",
    waitingOn: "Warehouse",
    cargoProfile: "Dangerous Goods",
    completionPct: 10,
  },
  {
    id: "SHP-2024-08567",
    referenceNo: "ORZ-KR-2024-08567",
    customer: "HanStar Electronics Co.",
    origin: "Busan, KR",
    destination: "New York, US",
    mode: "Ocean FCL",
    stage: "At Port",
    priority: "Medium",
    health: "Delayed",
    healthScore: 44,
    dueDate: "2024-12-06",
    daysUntilDue: 1,
    assignee: { name: "Marcus Webb", initials: "MW" },
    nextActionVerb: "Arrange Port Drayage",
    nextActionDetail: "Book drayage from NYNJ to Edison warehouse before free time expires",
    waitingOn: "Carrier",
    blockerNote: "Port congestion — vessel anchored outside NYNJ",
    cargoProfile: "High Value",
    completionPct: 80,
  },
  {
    id: "SHP-2024-08899",
    referenceNo: "ORZ-MX-2024-08899",
    customer: "Aztec Auto Parts LLC",
    origin: "Monterrey, MX",
    destination: "Dallas, US",
    mode: "Road",
    stage: "Out for Delivery",
    priority: "Medium",
    health: "On Track",
    healthScore: 88,
    dueDate: "2024-12-06",
    daysUntilDue: 1,
    assignee: { name: "Priya Sharma", initials: "PS" },
    nextActionVerb: "Confirm Delivery Window",
    nextActionDetail: "Call consignee warehouse to book delivery slot for tomorrow",
    waitingOn: "No One",
    cargoProfile: "Standard",
    completionPct: 90,
  },
  {
    id: "SHP-2024-07450",
    referenceNo: "ORZ-CN-2024-07450",
    customer: "BrightHome Furnishings",
    origin: "Guangzhou, CN",
    destination: "Sydney, AU",
    mode: "Ocean LCL",
    stage: "Export Customs",
    priority: "Medium",
    health: "On Track",
    healthScore: 82,
    dueDate: "2024-12-18",
    daysUntilDue: 13,
    assignee: { name: "David Chen", initials: "DC" },
    nextActionVerb: "Upload Customs Documents",
    nextActionDetail: "Upload packing list and commercial invoice to GACC portal",
    waitingOn: "No One",
    cargoProfile: "Standard",
    completionPct: 28,
  },

  // ── LOW PRIORITY ───────────────────────────────────────────────────────────
  {
    id: "SHP-2024-06712",
    referenceNo: "ORZ-AU-2024-06712",
    customer: "Koala Wines Pty Ltd.",
    origin: "Adelaide, AU",
    destination: "London, UK",
    mode: "Ocean FCL",
    stage: "Delivered",
    priority: "Low",
    health: "On Track",
    healthScore: 100,
    dueDate: "2024-11-30",
    daysUntilDue: -5,
    assignee: { name: "Sarah Lopez", initials: "SL" },
    nextActionVerb: "Close Shipment File",
    nextActionDetail: "Archive delivery confirmation POD and close the shipment record",
    waitingOn: "No One",
    cargoProfile: "Standard",
    completionPct: 100,
  },
  {
    id: "SHP-2024-06980",
    referenceNo: "ORZ-US-2024-06980",
    customer: "Summit Sports Inc.",
    origin: "Portland, US",
    destination: "Tokyo, JP",
    mode: "Air",
    stage: "Booking Confirmed",
    priority: "Low",
    health: "On Track",
    healthScore: 95,
    dueDate: "2025-01-28",
    daysUntilDue: 54,
    assignee: { name: "Marcus Webb", initials: "MW" },
    nextActionVerb: "Prepare Export Checklist",
    nextActionDetail: "Create documentation checklist — EEI, AES filing, AWB draft",
    waitingOn: "No One",
    cargoProfile: "Standard",
    completionPct: 8,
  },
  {
    id: "SHP-2024-07123",
    referenceNo: "ORZ-CA-2024-07123",
    customer: "Maple Leaf Foods Corp.",
    origin: "Toronto, CA",
    destination: "Dubai, AE",
    mode: "Ocean FCL",
    stage: "In Transit",
    priority: "Low",
    health: "On Track",
    healthScore: 79,
    dueDate: "2024-12-28",
    daysUntilDue: 23,
    assignee: { name: "Priya Sharma", initials: "PS" },
    nextActionVerb: "Monitor Vessel Position",
    nextActionDetail: "Check AIS tracking — ETA update expected Tuesday from MSC",
    waitingOn: "Carrier",
    cargoProfile: "Reefer",
    completionPct: 62,
  },
];

// ─── AI Daily Brief ───────────────────────────────────────────────────────────

export interface AIBriefItem {
  type: "warning" | "info" | "success" | "neutral";
  text: string;
}

export interface AIDailyBrief {
  generatedAt: string;
  estimatedWorkload: string;
  items: AIBriefItem[];
}

export const mockAIDailyBrief: AIDailyBrief = {
  generatedAt: "Today, 08:00 AM",
  estimatedWorkload: "3h 45m",
  items: [
    { type: "warning",  text: "2 shipments require immediate action — customs holds active" },
    { type: "warning",  text: "1 shipment (SHP-2024-08741) may miss ETA without ISF filing today" },
    { type: "info",     text: "3 customers waiting on documents: Nexus, HanStar, Pacific Retail" },
    { type: "success",  text: "No carrier disruptions or port closures detected on active routes" },
    { type: "neutral",  text: "4 shipments in transit — all tracking on schedule" },
  ],
};

// ─── Derived helpers ──────────────────────────────────────────────────────────

export const PRIORITY_ORDER: WQPriority[] = ["High", "Medium", "Low"];

export function groupByPriority(items: WQItem[]): Record<WQPriority, WQItem[]> {
  return {
    High:   items.filter((i) => i.priority === "High"),
    Medium: items.filter((i) => i.priority === "Medium"),
    Low:    items.filter((i) => i.priority === "Low"),
  };
}

// ─── Summary stats ────────────────────────────────────────────────────────────
export interface WorkQueueStats {
  totalShipments: number;
  critical: number;
  atRisk: number;
  overdueActions: number;
  onTrack: number;
  avgHealthScore: number;
}

export function computeStats(items: WQItem[]): WorkQueueStats {
  const scored = items.filter((i) => i.healthScore !== undefined);
  const avgHealthScore =
    scored.length > 0
      ? Math.round(scored.reduce((s, i) => s + (i.healthScore ?? 0), 0) / scored.length)
      : 0;
  return {
    totalShipments: items.length,
    critical: items.filter((i) => i.health === "Critical").length,
    atRisk: items.filter((i) => i.health === "At Risk" || i.health === "Delayed").length,
    overdueActions: items.filter((i) => i.daysUntilDue < 0 && i.stage !== "Delivered").length,
    onTrack: items.filter((i) => i.health === "On Track").length,
    avgHealthScore,
  };
}
