from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import get_db
from app.models.customs import CustomsClearance
from app.models.document import ShipmentDocument
from app.models.shipment import Shipment
from app.models.timeline import TimelineEvent
from app.schemas.customs import (
    CustomsClearanceCreate,
    CustomsClearanceResponse,
    CustomsClearanceUpdate,
)
from app.schemas.document import (
    ShipmentDocumentCreate,
    ShipmentDocumentResponse,
)
from app.schemas.timeline import (
    TimelineEventCreate,
    TimelineEventResponse,
)

router = APIRouter(tags=["customs & tracking"])


# ─────────────────────────────────────────────────────────────
# Customs Clearance
# ─────────────────────────────────────────────────────────────

@router.post(
    "/shipments/{shipment_id}/customs",
    response_model=CustomsClearanceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_customs_clearance(
    shipment_id: int,
    payload: CustomsClearanceCreate,
    db: Session = Depends(get_db),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    existing = (
        db.query(CustomsClearance)
        .filter(CustomsClearance.shipment_id == shipment_id)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=400,
            detail="Customs clearance record already exists for this shipment",
        )

    clearance = CustomsClearance(
        shipment_id=shipment_id,
        filing_type=payload.filing_type,
        document_number=payload.document_number,
        filing_date=payload.filing_date,
        port_code=payload.port_code,
        customs_house=payload.customs_house,
        status=payload.status,
        assessable_value=payload.assessable_value,
        duty_amount=payload.duty_amount,
        remarks=payload.remarks,
    )
    db.add(clearance)
    db.commit()
    db.refresh(clearance)
    return clearance


@router.get(
    "/shipments/{shipment_id}/customs",
    response_model=CustomsClearanceResponse,
)
def get_customs_clearance(
    shipment_id: int,
    db: Session = Depends(get_db),
):
    clearance = (
        db.query(CustomsClearance)
        .filter(CustomsClearance.shipment_id == shipment_id)
        .first()
    )
    if not clearance:
        raise HTTPException(
            status_code=404,
            detail="Customs clearance record not found for this shipment",
        )
    return clearance


@router.patch(
    "/shipments/{shipment_id}/customs",
    response_model=CustomsClearanceResponse,
)
def update_customs_clearance(
    shipment_id: int,
    payload: CustomsClearanceUpdate,
    db: Session = Depends(get_db),
):
    clearance = (
        db.query(CustomsClearance)
        .filter(CustomsClearance.shipment_id == shipment_id)
        .first()
    )
    if not clearance:
        raise HTTPException(
            status_code=404,
            detail="Customs clearance record not found for this shipment",
        )

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(clearance, field, value)

    db.commit()
    db.refresh(clearance)
    return clearance


# ─────────────────────────────────────────────────────────────
# Documents
# ─────────────────────────────────────────────────────────────

@router.post(
    "/shipments/{shipment_id}/documents",
    response_model=ShipmentDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_shipment_document(
    shipment_id: int,
    payload: ShipmentDocumentCreate,
    db: Session = Depends(get_db),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    doc = ShipmentDocument(
        shipment_id=shipment_id,
        name=payload.name,
        doc_type=payload.doc_type,
        file_url=payload.file_url,
        file_size=payload.file_size,
        status=payload.status,
        uploaded_by=payload.uploaded_by,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.get(
    "/shipments/{shipment_id}/documents",
    response_model=list[ShipmentDocumentResponse],
)
def get_shipment_documents(
    shipment_id: int,
    db: Session = Depends(get_db),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    return (
        db.query(ShipmentDocument)
        .filter(ShipmentDocument.shipment_id == shipment_id)
        .order_by(ShipmentDocument.uploaded_at.desc())
        .all()
    )


# ─────────────────────────────────────────────────────────────
# Milestones / Timeline
# ─────────────────────────────────────────────────────────────

@router.post(
    "/shipments/{shipment_id}/timeline",
    response_model=TimelineEventResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_timeline_event(
    shipment_id: int,
    payload: TimelineEventCreate,
    db: Session = Depends(get_db),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    event = TimelineEvent(
        shipment_id=shipment_id,
        stage=payload.stage,
        title=payload.title,
        description=payload.description,
        location=payload.location,
        occurred_at=payload.occurred_at,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.get(
    "/shipments/{shipment_id}/timeline",
    response_model=list[TimelineEventResponse],
)
def get_timeline_events(
    shipment_id: int,
    db: Session = Depends(get_db),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    return (
        db.query(TimelineEvent)
        .filter(TimelineEvent.shipment_id == shipment_id)
        .order_by(TimelineEvent.occurred_at.asc())
        .all()
    )

