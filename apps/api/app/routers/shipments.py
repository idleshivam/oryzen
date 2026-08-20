from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.job import Job
from app.models.shipment import Shipment
from app.schemas.shipment import ShipmentCreate

router = APIRouter()


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


@router.post("/shipments")
def create_shipment(
    shipment: ShipmentCreate,
    db: Session = Depends(get_db)
):
    job = db.query(Job).filter(Job.id == shipment.job_id).first()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    existing_shipment = (
        db.query(Shipment)
        .filter(Shipment.job_id == shipment.job_id)
        .first()
    )

    if existing_shipment:
        raise HTTPException(
            status_code=400,
            detail="Shipment already exists for this job"
        )

    new_shipment = Shipment(
        job_id=shipment.job_id,
        reference_no=shipment.reference_no,
        status=shipment.status,
        mode=shipment.mode,
        origin=shipment.origin,
        destination=shipment.destination,
        etd=shipment.etd,
        eta=shipment.eta,
        carrier=shipment.carrier,
        vessel=shipment.vessel,
        voyage_no=shipment.voyage_no,
        bl=shipment.bl,
        container_count=shipment.container_count,
        container_type=shipment.container_type,
        weight=shipment.weight,
        volume=shipment.volume,
        commodity=shipment.commodity,
        incoterm=shipment.incoterm,
    )

    db.add(new_shipment)
    db.commit()
    db.refresh(new_shipment)

    return {
        "message": "Shipment created successfully",
        "shipment": {
            "id": new_shipment.id,
            "job_id": new_shipment.job_id,
            "reference_no": new_shipment.reference_no,
            "status": new_shipment.status,
            "mode": new_shipment.mode,
            "origin": new_shipment.origin,
            "destination": new_shipment.destination,
            "etd": new_shipment.etd,
            "eta": new_shipment.eta,
            "carrier": new_shipment.carrier,
            "vessel": new_shipment.vessel,
            "voyage_no": new_shipment.voyage_no,
            "bl": new_shipment.bl,
            "container_count": new_shipment.container_count,
            "container_type": new_shipment.container_type,
            "weight": new_shipment.weight,
            "volume": new_shipment.volume,
            "commodity": new_shipment.commodity,
            "incoterm": new_shipment.incoterm,
            "created_at": new_shipment.created_at,
        }
    }
@router.get("/shipments")
def get_shipments(
    db: Session = Depends(get_db)
):
    shipments = db.query(Shipment).all()

    return {
        "shipments": [
            {
                "id": shipment.id,
                "job_id": shipment.job_id,
                "reference_no": shipment.reference_no,
                "status": shipment.status,
                "mode": shipment.mode,
                "origin": shipment.origin,
                "destination": shipment.destination,
                "etd": shipment.etd,
                "eta": shipment.eta,
                "carrier": shipment.carrier,
                "vessel": shipment.vessel,
                "voyage_no": shipment.voyage_no,
                "bl": shipment.bl,
                "container_count": shipment.container_count,
                "container_type": shipment.container_type,
                "weight": shipment.weight,
                "volume": shipment.volume,
                "commodity": shipment.commodity,
                "incoterm": shipment.incoterm,
                "created_at": shipment.created_at,
            }
            for shipment in shipments
        ]
    }

@router.get("/shipments/{shipment_id}")
def get_shipment(
    shipment_id: int,
    db: Session = Depends(get_db)
):
    shipment = (
        db.query(Shipment)
        .filter(Shipment.id == shipment_id)
        .first()
    )

    if not shipment:
        raise HTTPException(
            status_code=404,
            detail="Shipment not found"
        )

    return {
        "id": shipment.id,
        "job_id": shipment.job_id,
        "reference_no": shipment.reference_no,
        "status": shipment.status,
        "mode": shipment.mode,
        "origin": shipment.origin,
        "destination": shipment.destination,
        "etd": shipment.etd,
        "eta": shipment.eta,
        "carrier": shipment.carrier,
        "vessel": shipment.vessel,
        "voyage_no": shipment.voyage_no,
        "bl": shipment.bl,
        "container_count": shipment.container_count,
        "container_type": shipment.container_type,
        "weight": shipment.weight,
        "volume": shipment.volume,
        "commodity": shipment.commodity,
        "incoterm": shipment.incoterm,
        "created_at": shipment.created_at,
    }