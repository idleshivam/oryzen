# Oryzen System Architecture & Design

Oryzen is an operational platform and work-queue system tailored for **Freight Forwarders** and **Customs Brokers (CHAs)**. It automates logistics coordination, task assignment, status updates, and customs clearance workflows.

---

## 1. High-Level Architecture

```mermaid
graph TD
    User["Logistics Operator / CHA / Manager"]
    
    subgraph Frontend ["Web Application (apps/web)"]
        NextJS["Next.js 16 (App Router)"]
        WQ["Work Queue UI (Priority / Roles / Actions)"]
        SW["Shipment Workspace (Tracking / Tasks / Docs)"]
        NextJS --> WQ
        NextJS --> SW
    end
    
    subgraph Backend ["API Service (apps/api)"]
        FastAPI["FastAPI 0.139"]
        JobsRouter["/jobs Router"]
        ShipmentsRouter["/shipments Router"]
        FastAPI --> JobsRouter
        FastAPI --> ShipmentsRouter
    end

    subgraph Storage ["Database"]
        PG[("PostgreSQL 16")]
        Alembic["Alembic Migrations"]
    end

    User --> NextJS
    NextJS -->|REST API| FastAPI
    FastAPI -->|SQLAlchemy 2.0 (psycopg3)| PG
    Alembic -->|Schema Evolution| PG
```

---

## 2. Multi-Tenant Data Model & Entities

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ EMPLOYEES : "employs"
    ORGANIZATIONS ||--o{ CUSTOMERS : "owns"
    ORGANIZATIONS ||--o{ JOBS : "manages"
    ORGANIZATIONS ||--o{ ROLES : "defines"
    
    ROLES ||--o{ ROLE_PERMISSIONS : "has"
    PERMISSIONS ||--o{ ROLE_PERMISSIONS : "granted_to"
    
    CUSTOMERS ||--o{ JOBS : "places"
    JOBS ||--|| SHIPMENTS : "fulfills"
    
    SHIPMENTS ||--o{ SHIPMENT_ASSIGNMENTS : "assigned_to"
    EMPLOYEES ||--o{ SHIPMENT_ASSIGNMENTS : "works_on"

    SHIPMENTS ||--o| CUSTOMS_CLEARANCES : "customs"
    SHIPMENTS ||--o{ SHIPMENT_CONTAINERS : "carries"
    SHIPMENTS ||--o{ SHIPMENT_DOCUMENTS : "has"
    SHIPMENTS ||--o{ TIMELINE_EVENTS : "tracks"
    SHIPMENTS ||--o{ SHIPMENT_INVOICES : "billed_via"
    SHIPMENTS ||--o{ SHIPMENT_CHARGE_ITEMS : "costed_via"
```

### Core Entities:
1. **`Organization`**: Multi-tenant boundary. Freight forwarding companies or customs brokerages.
2. **`Employee`**: Operators, customs clearance specialists, accountants, managers.
3. **`Customer`**: Shippers, consignees, or billing parties with primary contact and account managers.
4. **`Job`**: Commercial shipment booking or order linked to an organization and customer.
5. **`Shipment`**: The physical movement of goods (Ocean FCL/LCL, Air, Road), holding reference numbers, ETD, ETA, carriers, vessels, B/L, and statuses.
6. **`CustomsClearance`**: Dedicated CHA filing entity tracking Bill of Entry / Shipping Bill, port codes, duty assessments, and Out of Charge (OOC).
7. **`ShipmentContainer`**: Equipment tracking, seal numbers, container types, free time days, discharge dates, and detention/demurrage (D&D) risk clocks.
8. **`ShipmentChargeItem` & `ShipmentInvoice`**: Buy rate (payable) vs Sell rate (receivable), gross margin profitability, and billing status.
9. **`ShipmentDocument` & `TimelineEvent`**: Document repository and physical milestone tracking.

---

## 3. Operational Workflows

### A. Freight Forwarding Flow
1. **Commercial Booking (Job)**: Customer confirms cargo details, origin, destination, cargo profile (Dangerous goods, Reefer, Standard).
2. **Shipment Dispatch**: Reference number generated, carrier booked, container details entered.
3. **Execution & Tracking**: Carrier updates, B/L issue, vessel departure, transshipment, arrival at port of discharge (POD).

### B. Customs Clearance (CHA) Flow
1. **Pre-Clearance & Checklist**: Document collection (Commercial Invoice, Packing List, BL/AWB, COO).
2. **Filing**: Bill of Entry (Import) or Shipping Bill (Export) submitted.
3. **Assessment & Duty Payment**: Customs queries addressed, valuation checked, duties paid.
4. **Examination & Out of Charge (OOC)**: Physical/X-ray inspection passed, OOC granted, cargo cleared for delivery.

---

## 4. Work Queue Paradigm

Unlike traditional ERPs that present passive tables, Oryzen's Work Queue presents an **action-oriented interface**:
- **Priority Buckets**: High (Critical / Delayed), Medium (At Risk), Low (On Track).
- **Next Action Clarity**: Displays the exact next action verb (e.g., "Verify SI Submission", "File Bill of Entry", "Pay Port Dues") and what team/entity is blocking it (`waitingOn`).
- **Role Adapters**: Adapts column visibility, statistics, and shortcuts based on whether the active user is a Freight Forwarder, CHA, Warehouse operator, or Finance manager.

