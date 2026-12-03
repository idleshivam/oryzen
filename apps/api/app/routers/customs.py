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
    DocumentExtractionRequest,
    DocumentExtractionResponse,
    ShipmentDocumentCreate,
    ShipmentDocumentResponse,
)
from app.schemas.timeline import (
    TimelineEventCreate,
    TimelineEventResponse,
)
from app.services.document_extraction import extract_document_fields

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


@router.post(
    "/shipments/{shipment_id}/documents/extract",
    response_model=DocumentExtractionResponse,
    status_code=status.HTTP_201_CREATED,
)
def ingest_and_extract_shipment_document(
    shipment_id: int,
    payload: DocumentExtractionRequest,
    db: Session = Depends(get_db),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    extracted_fields = extract_document_fields(
        payload.doc_type, payload.extracted_text
    )
    if not extracted_fields:
        raise HTTPException(
            status_code=422,
            detail="No supported labeled fields were found in the document text",
        )

    shipment_fields = {
        "bl",
        "carrier",
        "vessel",
        "voyage_no",
        "origin",
        "destination",
        "etd",
        "eta",
        "container_count",
        "container_type",
        "weight",
        "volume",
        "commodity",
        "incoterm",
    }
    customs_fields = {
        "document_number",
        "filing_date",
        "port_code",
        "customs_house",
        "assessable_value",
        "duty_amount",
    }

    updated_shipment_fields = []
    for field in shipment_fields.intersection(extracted_fields):
        setattr(shipment, field, extracted_fields[field])
        updated_shipment_fields.append(field)

    clearance = shipment.customs_clearance
    updated_customs_fields = []
    if payload.doc_type == "Shipping Bill":
        customs_updates = {
            field: extracted_fields[field]
            for field in customs_fields.intersection(extracted_fields)
        }
        customs_updates["filing_type"] = "Export"
        if clearance:
            for field, value in customs_updates.items():
                setattr(clearance, field, value)
                updated_customs_fields.append(field)
        else:
            clearance = CustomsClearance(
                shipment_id=shipment.id,
                **customs_updates,
            )
            db.add(clearance)
            updated_customs_fields.extend(customs_updates)
    elif payload.doc_type == "Commercial Invoice" and clearance:
        if "assessable_value" in extracted_fields:
            clearance.assessable_value = extracted_fields["assessable_value"]
            updated_customs_fields.append("assessable_value")

    document = ShipmentDocument(
        shipment_id=shipment_id,
        name=payload.name,
        doc_type=payload.doc_type,
        file_url=payload.file_url,
        file_size=payload.file_size,
        status="Received",
        uploaded_by=payload.uploaded_by,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return {
        "document": document,
        "extracted_fields": extracted_fields,
        "updated_shipment_fields": sorted(updated_shipment_fields),
        "updated_customs_fields": sorted(updated_customs_fields),
    }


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

