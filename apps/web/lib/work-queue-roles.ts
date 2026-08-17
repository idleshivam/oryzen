// ─── Work Queue Role Configuration ───────────────────────────────────────────
// Defines how the Work Queue adapts per user role.
// Each role can control visible columns, stat tiles, relevant "Waiting On"
// values, and optional widget slots injected at the top of the page.

export type WQRole =
  | "FreightForwarder"
  | "CHA"
  | "Warehouse"
  | "Finance"
  | "Manager";

export interface WQColumnConfig {
  mode: boolean;
  route: boolean;
  stage: boolean;
  health: boolean;
  dueDate: boolean;
  progress: boolean;
  assignee: boolean;
  cargoProfile: boolean;
  waitingOn: boolean;
}

export interface WQRoleConfig {
  role: WQRole;
  label: string;
  description: string;
  icon: string;
  columns: WQColumnConfig;
  /** Stat tile keys to show (order matters) */
  statTiles: Array<"total" | "critical" | "atRisk" | "overdue" | "onTrack" | "health">;
  /** Top page context message */
  contextMessage: string;
  /** Default queue heading */
  queueHeading: string;
}

export const ROLE_CONFIGS: Record<WQRole, WQRoleConfig> = {
  FreightForwarder: {
    role: "FreightForwarder",
    label: "Freight Forwarder",
    description: "Full operational view",
    icon: "🚢",
    columns: {
      mode: true,
      route: true,
      stage: true,
      health: true,
      dueDate: true,
      progress: true,
      assignee: true,
      cargoProfile: true,
      waitingOn: true,
    },
    statTiles: ["total", "critical", "atRisk", "overdue", "onTrack"],
    contextMessage: "Grouped by priority — all operational shipments",
    queueHeading: "My Work Queue",
  },

  CHA: {
    role: "CHA",
    label: "Customs Agent",
    description: "Customs-focused view",
    icon: "🛃",
    columns: {
      mode: true,
      route: true,
      stage: true,
      health: true,
      dueDate: true,
      progress: false,
      assignee: true,
      cargoProfile: true,
      waitingOn: true,
    },
    statTiles: ["total", "critical", "overdue", "onTrack"],
    contextMessage: "Shipments requiring customs attention",
    queueHeading: "Customs Queue",
  },

  Warehouse: {
    role: "Warehouse",
    label: "Warehouse",
    description: "Inbound & outbound view",
    icon: "🏭",
    columns: {
      mode: true,
      route: false,
      stage: true,
      health: true,
      dueDate: true,
      progress: true,
      assignee: false,
      cargoProfile: true,
      waitingOn: false,
    },
    statTiles: ["total", "onTrack", "atRisk", "overdue"],
    contextMessage: "Cargo arrivals and dispatch scheduled today",
    queueHeading: "Warehouse Queue",
  },

  Finance: {
    role: "Finance",
    label: "Finance",
    description: "Billing & collections view",
    icon: "💰",
    columns: {
      mode: false,
      route: true,
      stage: true,
      health: false,
      dueDate: true,
      progress: false,
      assignee: true,
      cargoProfile: false,
      waitingOn: true,
    },
    statTiles: ["total", "overdue", "onTrack"],
    contextMessage: "Shipments with pending invoices or finance approvals",
    queueHeading: "Finance Queue",
  },

  Manager: {
    role: "Manager",
    label: "Operations Manager",
    description: "Full team overview",
    icon: "📊",
    columns: {
      mode: true,
      route: true,
      stage: true,
      health: true,
      dueDate: true,
      progress: true,
      assignee: true,
      cargoProfile: true,
      waitingOn: true,
    },
    statTiles: ["total", "critical", "atRisk", "overdue", "onTrack", "health"],
    contextMessage: "Full team operational overview",
    queueHeading: "Operations Dashboard",
  },
};

export const DEFAULT_ROLE: WQRole = "FreightForwarder";
