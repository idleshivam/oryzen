import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.auth import router as auth_router
from app.routers.client_portal import router as client_portal_router
from app.routers.containers import router as containers_router
from app.routers.customs import router as customs_router
from app.routers.employees import router as employees_router
from app.routers.finance import router as finance_router
from app.routers.freight_quotes import router as freight_quotes_router
from app.routers.jobs import router as jobs_router
from app.routers.shipments import router as shipments_router
from app.routers.tracking_webhooks import router as tracking_webhooks_router
from app.services.email_digest import (
    email_digest_configured,
    run_email_digest_scheduler,
)
from app.services.notification_manager import (
    notification_delivery_configured,
    run_message_queue_scheduler,
    selected_shipment_alert_channels,
)


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler_tasks = []
    if email_digest_configured():
        scheduler_tasks.append(
            asyncio.create_task(run_email_digest_scheduler())
        )
    elif os.getenv("EMAIL_DIGEST_ENABLED", "true").casefold() != "true":
        logger.info("Daily email digest scheduler is disabled by configuration")
    else:
        logger.warning(
            "Daily email digest scheduler is disabled; configure SMTP_HOST and SMTP_FROM"
        )
    if notification_delivery_configured():
        scheduler_tasks.append(
            asyncio.create_task(run_message_queue_scheduler())
        )
    elif selected_shipment_alert_channels():
        logger.warning(
            "Shipment alert queue will retain messages until its configured "
            "SMTP or Twilio provider is available"
        )
    try:
        yield
    finally:
        for task in scheduler_tasks:
            task.cancel()
        for task in scheduler_tasks:
            try:
                await task
            except asyncio.CancelledError:
                pass


app = FastAPI(
    title="Oryzen API",
    version="0.1.0",
    description="Operational API for Freight Forwarders and Customs Agents (CHA)",
    lifespan=lifespan,
)

# CORS configuration for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth_router)
app.include_router(employees_router)
app.include_router(jobs_router)
app.include_router(shipments_router)
app.include_router(customs_router)
app.include_router(containers_router)
app.include_router(finance_router)
app.include_router(freight_quotes_router)
app.include_router(tracking_webhooks_router)
app.include_router(client_portal_router)


@app.get("/")
def root():
    return {
        "service": "Oryzen API",
        "version": "0.1.0",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "oryzen-api",
        "version": "0.1.0",
    }
