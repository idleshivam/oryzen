# Oryzen

Oryzen is a high-velocity operational system designed for **Freight Forwarders** and **Customs Agents (CHAs)**. It replaces fragmented spreadsheets and legacy freight software with an action-first **Work Queue** and end-to-end shipment workspaces.

---

## Architecture Overview

- **`apps/web`**: Next.js 16 (App Router), React 19, Tailwind CSS v4, TypeScript.
- **`apps/api`**: Python 3.12+, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL (psycopg3).
- **`infrastructure/`**: Docker Compose configuration for local PostgreSQL service.
- **`docs/`**: Architecture diagrams and system design documentation.

---

## Getting Started

### 1. Prerequisites
- Docker & Docker Compose
- Node.js 20+ & npm / pnpm
- Python 3.12+

### 2. Start PostgreSQL
From the repository root:
```bash
docker compose up -d
```
This spins up PostgreSQL 16 on port `5432` with database `oryzen` and user `oryzen_app`.

### 3. Start Backend API
```bash
cd apps/api

# Create and activate virtual environment (if not already created)
python -m venv .venv
source .venv/bin/activate  # On Windows PowerShell: .venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start API server
uvicorn app.main:app --reload --port 8000
```
Interactive API documentation will be available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

### Shipment operations API

- New shipments start in `Draft`. Advance them with `PATCH /shipments/{id}/status`
  through `Draft -> Customs Filing Pending -> Cleared -> Gate-in Pending ->
  In Transit -> Delivered`. Statuses cannot be skipped; a shipment can move to
  `Cleared` only after customs reaches Out of Charge and assessed duty is paid.
  Every transition adds a timeline event.
- `GET /work-queue` returns actionable customs-filing, unpaid-duty, and gate-in
  tasks plus container demurrage/detention escalations, prioritized by urgency.
  Container clocks escalate to `WARNING` under 48 hours and `CRITICAL` at 24
  hours or less / once overdue. Filter with `task_type` and/or `employee_id`
  (active shipment assignments only).
- Container deadlines may be entered directly as `demurrage_free_until` and
  `detention_free_until`, or derived from `discharge_date` + `free_days` and
  `gated_out_date` + `detention_free_days`. Responses include accrued exposure,
  daily rates, and escalation levels. Exposure rounds any partial overdue day up
  to a full day and stops when the container is gated out / returned empty.
- Charge items accept `cost_amount` (legacy `buy_amount` is still accepted),
  `sell_amount`, and `tax_rate_percent`. Pass-through disbursements must be billed
  at cost and are non-taxable. Agency services are taxable by default; configure
  the jurisdiction-appropriate rate per charge. Tax defaults to 0% until set.
- `POST /shipments/{id}/documents/extract` records a Shipping Bill, Bill of
  Lading, or Commercial Invoice and maps supported labeled fields into the
  shipment/customs record. Supply `name`, `doc_type`, `file_url`, and
  `extracted_text`; the text should be produced by an OCR/text-extraction step
  when the source is a scanned or binary document. The endpoint does not perform
  OCR on uploaded files.

### 4. Start Web Application
```bash
cd apps/web

# Install dependencies
npm install

# Start Next.js development server
npm run dev
```
Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## Project Structure

```
oryzen/
├── apps/
│   ├── api/                 # FastAPI backend service
│   │   ├── alembic/         # Database migrations
│   │   └── app/
│   │       ├── models/      # SQLAlchemy ORM models (multi-tenant, jobs, shipments, RBAC)
│   │       ├── routers/     # API route handlers (/jobs, /shipments)
│   │       └── schemas/     # Pydantic request/response models
│   └── web/                 # Next.js web application
│       ├── app/             # App router pages (/, /shipment/[id])
│       ├── components/      # UI components (Work Queue, Shipment Workspace)
│       └── lib/             # API client, role configs, mock data
├── docker-compose.yml       # Local PostgreSQL database orchestrator
├── docs/                    # Architectural specs and system design
└── infrastructure/          # Deployment and infrastructure files
```

