// ─── Mock Shipment Data ──────────────────────────────────────────────────────
// Used exclusively by the Shipment Workspace page during development.

export const SHIPMENT_STATUSES = [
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
  "Customs Clearance",
  "Delivered",
  "Delayed",
] as const;

export type ShipmentStatus = (typeof SHIPMENT_STATUSES)[number];

export function isShipmentStatus(status: string): status is ShipmentStatus {
  return SHIPMENT_STATUSES.includes(status as ShipmentStatus);
}

export type DocumentStatus =
  | "Received"
  | "Pending"
  | "Approved"
  | "Verified"
  | "Rejected";
export type TaskStatus = "Done" | "In Progress" | "Pending" | "Blocked";
export type TaskPriority = "High" | "Medium" | "Low";

export interface ShipmentSummary {
  id: string;
  referenceNo: string;
  status: ShipmentStatus;
  mode: "Ocean FCL" | "Ocean LCL" | "Air" | "Road";
  origin: string;
  destination: string;
  etd: string;
  eta: string;
  carrier: string;
  vessel: string;
  voyageNo: string;
  bl: string;
  containerCount: number;
  containerType: string;
  weight: string;
  volume: string;
  commodity: string;
  incoterm: string;
}

export interface Customer {
  name: string;
  code: string;
  contact: string;
  email: string;
  phone: string;
  address: string;
  accountManager: string;
}

export interface Booking {
  bookingNo: string;
  bookingDate: string;
  shipper: string;
  consignee: string;
  notifyParty: string;
  portOfLoading: string;
  portOfDischarge: string;
  placeOfDelivery: string;
  freightTerms: "Prepaid" | "Collect";
  specialInstructions: string;
}

export interface ShipmentDocument {
  id: string;
  name: string;
  type: string;
  status: DocumentStatus;
  uploadedBy: string;
  uploadedAt: string;
  size: string;
}

export interface Task {
  id: string;
  title: string;
  assignee: string;
  dueDate: string;
  status: TaskStatus;
  priority: TaskPriority;
}

export interface TimelineEvent {
  id: string;
  date: string;
  time: string;
  event: string;
  location: string;
  description: string;
  isCompleted: boolean;
  isCurrent: boolean;
}

export interface Note {
  id: string;
  author: string;
  initials: string;
  date: string;
  content: string;
  isPinned: boolean;
}

export interface Shipment {
  summary: ShipmentSummary;
  customer: Customer;
  booking: Booking;
  documents: ShipmentDocument[];
  tasks: Task[];
  timeline: TimelineEvent[];
  notes: Note[];
}

// ─── Mock Data ───────────────────────────────────────────────────────────────

export const mockShipment: Shipment = {
  summary: {
    id: "SHP-2024-08741",
    referenceNo: "ORZ-US-2024-08741",
    status: "In Transit",
    mode: "Ocean FCL",
    origin: "Shanghai, CN",
    destination: "Los Angeles, US",
    etd: "2024-11-14",
    eta: "2024-12-08",
    carrier: "COSCO Shipping",
    vessel: "COSCO UNIVERSE",
    voyageNo: "0112E",
    bl: "COSU6285049120",
    containerCount: 2,
    containerType: "40' HC",
    weight: "18,450 kg",
    volume: "58.2 CBM",
    commodity: "Electronic Components",
    incoterm: "FOB",
  },

  customer: {
    name: "Nexus Technologies Inc.",
    code: "NXTECH-001",
    contact: "Rachel Kim",
    email: "r.kim@nexustech.com",
    phone: "+1 (415) 882-3940",
    address: "2200 Innovation Drive, San Jose, CA 95134, USA",
    accountManager: "David Chen",
  },

  booking: {
    bookingNo: "BKG-2024-08741",
    bookingDate: "2024-10-28",
    shipper: "Shanghai Horizon Electronics Co., Ltd.",
    consignee: "Nexus Technologies Inc.",
    notifyParty: "Nexus Technologies Inc. — Logistics Dept.",
    portOfLoading: "Shanghai, CN (CNSHA)",
    portOfDischarge: "Los Angeles, CA, US (USLAX)",
    placeOfDelivery: "San Jose, CA, US",
    freightTerms: "Prepaid",
    specialInstructions:
      "Handle with care — fragile electronics. Temperature must remain between 15–25°C during transit. Do not stack more than 3 containers high.",
  },

  documents: [
    {
      id: "doc-001",
      name: "Bill of Lading",
      type: "BL",
      status: "Approved",
      uploadedBy: "David Chen",
      uploadedAt: "2024-11-15 09:32",
      size: "1.2 MB",
    },
    {
      id: "doc-002",
      name: "Commercial Invoice",
      type: "Invoice",
      status: "Approved",
      uploadedBy: "Rachel Kim",
      uploadedAt: "2024-11-13 14:17",
      size: "340 KB",
    },
    {
      id: "doc-003",
      name: "Packing List",
      type: "Packing List",
      status: "Approved",
      uploadedBy: "Rachel Kim",
      uploadedAt: "2024-11-13 14:20",
      size: "228 KB",
    },
    {
      id: "doc-004",
      name: "Certificate of Origin",
      type: "CO",
      status: "Received",
      uploadedBy: "Agent SH",
      uploadedAt: "2024-11-16 11:05",
      size: "512 KB",
    },
    {
      id: "doc-005",
      name: "Export Customs Declaration",
      type: "Customs",
      status: "Approved",
      uploadedBy: "Agent SH",
      uploadedAt: "2024-11-14 08:00",
      size: "680 KB",
    },
    {
      id: "doc-006",
      name: "ISF Filing",
      type: "ISF",
      status: "Pending",
      uploadedBy: "—",
      uploadedAt: "—",
      size: "—",
    },
  ],

  tasks: [
    {
      id: "tsk-001",
      title: "Confirm container pickup appointment",
      assignee: "David Chen",
      dueDate: "2024-11-12",
      status: "Done",
      priority: "High",
    },
    {
      id: "tsk-002",
      title: "Submit ISF filing to CBP",
      assignee: "Sarah Lopez",
      dueDate: "2024-11-20",
      status: "In Progress",
      priority: "High",
    },
    {
      id: "tsk-003",
      title: "Obtain Certificate of Origin endorsement",
      assignee: "Agent SH",
      dueDate: "2024-11-22",
      status: "Pending",
      priority: "Medium",
    },
    {
      id: "tsk-004",
      title: "Arrange customs broker appointment — LA port",
      assignee: "Sarah Lopez",
      dueDate: "2024-12-02",
      status: "Pending",
      priority: "Medium",
    },
    {
      id: "tsk-005",
      title: "Coordinate drayage from port to warehouse",
      assignee: "David Chen",
      dueDate: "2024-12-09",
      status: "Pending",
      priority: "Low",
    },
    {
      id: "tsk-006",
      title: "Send arrival notice to consignee",
      assignee: "David Chen",
      dueDate: "2024-12-05",
      status: "Blocked",
      priority: "High",
    },
  ],

  timeline: [
    {
      id: "evt-001",
      date: "2024-10-28",
      time: "09:00",
      event: "Booking Confirmed",
      location: "Shanghai, CN",
      description: "Shipment booking confirmed with COSCO Shipping. Space allocated on COSCO UNIVERSE voyage 0112E.",
      isCompleted: true,
      isCurrent: false,
    },
    {
      id: "evt-002",
      date: "2024-11-12",
      time: "14:30",
      event: "Cargo Received at CFS",
      location: "Shanghai Waigaoqiao CFS",
      description: "All cargo received and verified at container freight station. 2 × 40' HC containers stuffed and sealed.",
      isCompleted: true,
      isCurrent: false,
    },
    {
      id: "evt-003",
      date: "2024-11-14",
      time: "06:00",
      event: "Export Customs Cleared",
      location: "Shanghai Customs, CN",
      description: "Export declaration approved. All customs formalities completed.",
      isCompleted: true,
      isCurrent: false,
    },
    {
      id: "evt-004",
      date: "2024-11-14",
      time: "18:45",
      event: "Vessel Departed",
      location: "Port of Shanghai (CNSHA)",
      description: "COSCO UNIVERSE departed Shanghai on schedule for Los Angeles.",
      isCompleted: true,
      isCurrent: false,
    },
    {
      id: "evt-005",
      date: "2024-11-28",
      time: "—",
      event: "Vessel at Sea — Pacific Crossing",
      location: "Pacific Ocean",
      description: "Vessel currently crossing the Pacific. AIS tracking shows on-schedule arrival.",
      isCompleted: false,
      isCurrent: true,
    },
    {
      id: "evt-006",
      date: "2024-12-08",
      time: "—",
      event: "Vessel Arrival — Port of LA",
      location: "Los Angeles, CA, US (USLAX)",
      description: "Expected arrival at Port of Los Angeles.",
      isCompleted: false,
      isCurrent: false,
    },
    {
      id: "evt-007",
      date: "2024-12-09",
      time: "—",
      event: "Import Customs Clearance",
      location: "CBP — Port of Los Angeles",
      description: "ISF and customs entry to be filed. Customs examination may apply.",
      isCompleted: false,
      isCurrent: false,
    },
    {
      id: "evt-008",
      date: "2024-12-10",
      time: "—",
      event: "Cargo Delivered",
      location: "San Jose, CA, US",
      description: "Final delivery to Nexus Technologies Inc. warehouse.",
      isCompleted: false,
      isCurrent: false,
    },
  ],

  notes: [
    {
      id: "note-001",
      author: "David Chen",
      initials: "DC",
      date: "2024-11-16 10:15",
      content:
        "Called COSCO customer service — confirmed vessel is on schedule. No delays expected due to weather. ETA remains 08 Dec.",
      isPinned: true,
    },
    {
      id: "note-002",
      author: "Sarah Lopez",
      initials: "SL",
      date: "2024-11-15 16:40",
      content:
        "ISF filing in progress. Waiting for final HTS codes from Rachel Kim at Nexus. Should be resolved by EOD Monday.",
      isPinned: false,
    },
    {
      id: "note-003",
      author: "Rachel Kim",
      initials: "RK",
      date: "2024-11-14 09:20",
      content:
        "Customer confirmed: delivery address updated to 2200 Innovation Drive. Please update all documents accordingly.",
      isPinned: false,
    },
  ],
};
