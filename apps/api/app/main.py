from fastapi import FastAPI
from app.routers.jobs import router as jobs_router
from app.routers.shipments import router as shipments_router

app = FastAPI(
    title="Oryzen API",
    version="0.1.0"
)

# Register routers
app.include_router(jobs_router)
app.include_router(shipments_router)


@app.get("/")
def root():
    return {
        "service": "Oryzen API",
        "version": "0.1.0",
        "docs": "/docs"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "oryzen-api",
        "version": "0.1.0"
    }