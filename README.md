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
  Lading, Commercial Invoice, Packing List, or Customs Challan and maps
  supported labeled fields into the shipment/customs record. Supply `name`,
  `doc_type`, `file_url`, and `extracted_text`; the text should be produced by
  an OCR/text-extraction step when the source is a scanned or binary document.
  The endpoint does not perform OCR on uploaded files.
- `GET /shipments/{id}/customs/checklist` returns the required pre-filing
  documents for the clearance direction. Import requires Commercial Invoice,
  Packing List, Bill of Lading, and Certificate of Origin; Export requires
  Commercial Invoice, Packing List, Shipping Bill, and Certificate of Origin.
  Uploads start as `Received`; use `PATCH /shipments/{id}/documents/{document_id}`
  with `{"status":"Verified"}` after review. Customs cannot move to `Cleared`
  until every required document is verified.
- Maintain jurisdiction-specific tariff entries with `POST /customs/tariffs`,
  look them up with `GET /customs/tariffs?country_code=IN&hs_code=...`, and
  update rates with `PATCH /customs/tariffs/{tariff_id}`. Rates are not seeded:
  load current official rates for the jurisdiction before calculating.
- Add each shipment's classified goods with
  `POST /shipments/{id}/customs/duty-lines` using an HS code and assessable
  value. Duty estimates calculate BCD and Cess on assessable value, then GST on
  assessable value plus BCD and Cess, rounding components to two decimals.
  Other levies (for example, surcharge) are not included. Ingest a Customs
  Challan with `POST /shipments/{id}/documents/extract` to compare its extracted
  duty amount against the calculated total. Customs cannot move to `Cleared`
  until at least one duty line exists and the calculated and challan totals
  match within 0.01, in addition to the existing duty payment and Out of Charge
  checks. Estimates depend on maintaining accurate, current local tariff data.
- Carrier tracking updates can be posted to
  `POST /api/v1/integrations/tracking/webhook`. Configure
  `TRACKING_WEBHOOK_SECRET` on the API and send the same value in the
  `X-Tracking-Webhook-Secret` header. The endpoint accepts common camelCase and
  snake_case field names, a single event or an `events` batch, and recognizes
  Gate-In (`GTIN`), Vessel Departure (`DEPA`), Discharged (`DISC`), Gate-Out
  (`GTOT`), and Empty Returned events. Gate-In, departure, and discharge
  advance only along an allowed shipment transition; out-of-order events are
  recorded without regressing shipment status. Discharge starts demurrage when
  no deadline was supplied, Gate-Out stops demurrage and starts detention, and
  Empty Returned stops detention. Events are deduplicated and written to the
  shipment timeline as system-generated audit entries. The API returns `503`
  until the webhook secret is configured.

### Client tracking portal, digests and notifications

- Client tracking links are created with authenticated
  `POST /shipments/{id}/tracking-link` (requires `shipment.update` and an
  organization-scoped bearer token). The shipment workspace's **Share
  Tracking** action signs in the staff member and creates the link; credentials
  are cleared and the bearer token is held in memory only for that workspace
  session. The optional `expires_in_days` value
  defaults to 30 and must be between 1 and 365. The raw token is returned once;
  only its SHA-256 hash is stored. Creating a replacement link revokes previous
  links for that shipment. Use `DELETE /shipments/{id}/tracking-link` to revoke
  active links. Share the returned `/track/{token}` path with the client. The
  public page displays shipment milestones, container status and textual route
  waypoints; it is not a geospatial map. It omits customer contacts, internal
  notes, and financial data. Verified/approved customs documents are shown only
  after Out of Charge and only when their type is an approved customs document.
  Expired, revoked, and unknown tokens all return `404`.
- The daily email digest runs at 08:00 UTC and sends each organization a
  separate digest to its active Admin employees. It includes active shipment
  statuses, container demurrage/detention deadlines within 48 hours or overdue,
  and customs compliance holds. Configure `SMTP_HOST`, `SMTP_PORT`,
  `SMTP_FROM`, and (when needed) `SMTP_USER` / `SMTP_PASSWORD` in
  `apps/api/.env`; `SMTP_STARTTLS` defaults to `true`. `EMAIL_DIGEST_ENABLED`
  defaults to `true`; if SMTP host/from are missing, the scheduler is disabled
  and the API logs a warning. A database delivery claim prevents duplicate
  sends when multiple API workers run.
- Shipment status alerts use the transactional `message_queue` outbox. The API
  records alerts in the same transaction as status/timeline changes; the
  standalone worker claims and delivers them. Run `python -m
  app.notification_worker` from `apps/api` in a separate process alongside
  `uvicorn`. Alternatively, build and start the API and worker containers with
  `cp apps/api/.env.example apps/api/.env` (then configure its provider values)
  followed by `docker compose --env-file apps/api/.env --profile app up --build -d`.
  Both containers use the same `oryzen-api:dev` image. The API no longer polls
  the notification queue.
- Customer notification settings are available at
  `GET /customers/{customer_id}/notification-preferences` (`customer.view`),
  `PATCH /customers/{customer_id}/notification-preferences/{channel}`,
  `POST /customers/{customer_id}/notification-preferences/{channel}/consent`,
  and `POST /customers/{customer_id}/notification-preferences/{channel}/revoke`
  (the write operations require `customer.update`). All routes are
  organization-scoped. SMS and WhatsApp remain default-deny until explicitly
  enabled with recorded active consent bound to the contact on file when
  consent was captured; revocation, missing consent, disabled channels, or
  changed customer contacts suppress queued messages with a non-sensitive
  reason. Email keeps legacy delivery when no preference exists, but a disabled
  or revoked email preference blocks it. Internal employee notifications do
  not use customer consent checks.
- The worker retries transient provider failures with capped exponential
  backoff, marks permanent/exhausted failures, and continues after unexpected
  per-message or polling errors. Suppressed deliveries are terminal audit
  records and do not consume provider attempts. Configure `SHIPMENT_ALERT_CHANNELS`,
  SMTP values, and Twilio values in `apps/api/.env`. Apply the reviewed Alembic
  migrations before deploying the API and worker; neither process runs schema
  migrations automatically. The Compose secret defaults are for local
  development only; replace `SECRET_KEY` and `TRACKING_WEBHOOK_SECRET` for any
  shared or production deployment, and do not commit the `.env` file.
- The PostgreSQL `SKIP LOCKED` integration test runs only when
  `POSTGRES_TEST_DATABASE_URL` points to a dedicated database whose name
  contains `test`; it creates and removes an isolated temporary schema. Without
  that URL, the test is skipped. SQLite unit tests do not validate row-locking.

### Auto-routing and freight quotations

- Add contracted lane rates with authenticated `POST /rate-cards`. Each rate
  stores carrier, ocean/air service mode, currency, freight, origin and
  destination THC, CHA fee, transport, transit days, validity dates, and a
  default margin. Use `GET /rate-cards` to search within your organization and
  `PATCH /rate-cards/{rate_card_id}` to update or deactivate a card.
- Create a customer quote with `POST /quotes`, supplying `customer_id`, origin,
  destination, transport mode, and currency. The engine considers only active,
  currently valid cards for that exact organization, lane, mode, and currency,
  then selects the lowest-cost carrier (using transit time to break ties).
  Currency is never converted implicitly. The selected rate-card margin is
  used by default; `margin_percent` can override it, including a zero-margin
  quote. Quotes snapshot their rates and sell prices so later card changes do
  not alter existing offers.
- Download a client-ready PDF with `GET /quotes/{quote_id}/pdf`; it shows the
  customer-facing service prices and quote validity, not internal costs or
  margin. `GET /quotes` lists the organization's saved quotes. These endpoints
  are tenant-scoped: quote and rate-card reads require `job.view`, while rate
  maintenance and quote creation require `job.create`. Run `alembic upgrade
  head` to create the rate-card and quote tables.

### Multi-container shipment splitting

- Split an existing container from a master shipment with authenticated
  `POST /shipments/{shipment_id}/containers/{container_id}/split`, requiring
  `job.create`. Supply a unique `child_reference_no`, the House Bill of Lading
  as `house_bl`, and a reason (`customs_inspection`, `rollover`,
  `partial_gate_in`, or `other`). Optional child-level `weight`, `volume`, and
  `notes` can also be supplied.
- The new sub-shipment shares the master's job/customer, route, mode, carrier,
  vessel/voyage, status, commodity, and incoterm; it stores the House B/L and
  selected container's type. Shipment-level weight/volume totals are not copied.
  The existing container record is reassigned rather than cloned, preserving
  its identity, free-time deadlines, and penalty rates. The master must retain
  at least one container; its count and container type are recalculated.
- Each split creates a completed work item and timeline audit events on both
  shipments in the same database transaction. Retrieve split history from
  authenticated `GET /shipments/{shipment_id}/split-work-items` (`job.view`);
  the endpoint is organization-scoped and works for either the master or a
  sub-shipment. Apply `alembic upgrade head` to add the parent-shipment link
  and split-work-item table.

### Shipment exception alerts

- Every actual status transition made through `PATCH /shipments/{id}/status` or
  an accepted carrier tracking webhook writes customer notifications to the
  `message_queue` outbox in the same transaction as the shipment timeline
  event. Duplicate tracking webhooks do not enqueue duplicate alerts. Messages
  include the shipment reference, route, previous/new status, and an available
  tracking location. Operator notes are not sent to customers; exception-hold
  emails use a rich HTML layout.
- Set `SHIPMENT_ALERT_CHANNELS` in `apps/api/.env` to a comma-separated
  selection of `email`, `sms`, or `whatsapp` (default: `email`). Recipients
  come from the linked customer's email and phone fields. Configure SMTP using
  the existing `SMTP_*` settings for email. For Twilio, configure
  `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, and `TWILIO_FROM_NUMBER` for SMS;
  WhatsApp additionally uses `TWILIO_WHATSAPP_FROM` and an approved
  `TWILIO_WHATSAPP_CONTENT_SID` template containing a single `{{1}}` variable
  for the notification text. The queue is retained if a selected provider is
  not configured, and the API logs that delivery is paused rather than
  blocking shipment operations.
- The worker polls queued messages, claims batches safely across API workers,
  retries transient delivery errors with exponential backoff (up to five
  attempts), and records sent/failed status and provider IDs. Enable Twilio
  only after confirming the customer phone numbers and approved messaging
  templates/consent for your account.
- `EXCEPTION_HOLD` can be entered from any non-delivered shipment status.
  Recovery can return to the held status or advance to its normal next
  transition; the previous status is recorded, and existing customs clearance
  checks still apply. Exception holds and their release both generate alerts.
  Apply `alembic upgrade head` to create the queue and hold-state fields.

### AI-assisted document discrepancy review

- The authenticated
  `POST /shipments/{id}/documents/extract` endpoint accepts OCR text for a Bill
  of Lading, Commercial Invoice, or Packing List. It first stores a structured
  fact summary, then compares total weight, HTS codes, package count, consignee
  details, and line-item descriptions/codes as soon as the latest facts for all
  three document types are available. Findings are review flags only; they do
  not automatically block customs filing.
- Configure `GEMINI_API_KEY` and optionally `GEMINI_MODEL` (defaults to
  `gemini-2.5-flash`) in `apps/api/.env`. When configured, the submitted OCR text
  is sent to Google Gemini for structured fact extraction; the extracted
  structured facts and comparison report are retained, but raw OCR text is not
  stored by this pipeline. Do not enable the integration unless your
  organization's document handling terms permit this processing.
- `GET /shipments/{id}/documents/discrepancies` returns the latest analysis.
  `POST /shipments/{id}/documents/{document_id}/discrepancies/retry` accepts
  replacement OCR text for an individual comparison document and retries its
  extraction. Both endpoints, and the extraction endpoint, require the
  corresponding `customs.view` or `customs.update` permission and are scoped to
  the caller's organization. Reports distinguish `pending`, `clear`, `flagged`,
  `unavailable`, and `failed`; missing Gemini configuration can be addressed
  and retried without retaining the original OCR text.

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

