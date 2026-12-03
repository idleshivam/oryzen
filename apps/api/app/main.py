from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.auth import router as auth_router
from app.routers.containers import router as containers_router
from app.routers.customs import router as customs_router
from app.routers.employees import router as employees_router
from app.routers.finance import router as finance_router
from app.routers.jobs import router as jobs_router
from app.routers.shipments import router as shipments_router
from app.routers.tracking_webhooks import router as tracking_webhooks_router

app = FastAPI(
    title="Oryzen API",
    version="0.1.0",
    description="Operational API for Freight Forwarders and Customs Agents (CHA)",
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
app.include_router(tracking_webhooks_router)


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
