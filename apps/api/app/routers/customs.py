from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.auth import get_db, require_permission
from app.models.customs import (
    CustomsClearance,
    CustomsDutyLineItem,
    CustomsTariffRate,
)
from app.models.document import ShipmentDocument
from app.models.employee import Employee
from app.models.job import Job
from app.models.shipment import Shipment
from app.models.timeline import TimelineEvent
from app.schemas.customs import (
    CustomsDocumentChecklistResponse,
    CustomsClearanceCreate,
    CustomsClearanceResponse,
    CustomsClearanceUpdate,
    CustomsDutyLineItemCreate,
    CustomsDutyLineItemResponse,
    CustomsDutySummary,
    CustomsTariffRateCreate,
    CustomsTariffRateResponse,
    CustomsTariffRateUpdate,
    ShipmentDocumentReview,
)
from app.schemas.document import (
    DocumentExtractionRequest,
    DocumentExtractionResponse,
    ShipmentDocumentCreate,
    ShipmentDocumentResponse,
)
from app.schemas.document_discrepancy import (
    DiscrepancyFactsExtractionRequest,
    DocumentDiscrepancyResponse,
)
from app.schemas.timeline import (
    TimelineEventCreate,
    TimelineEventResponse,
)
from app.services.document_extraction import extract_document_fields
from app.services.document_discrepancy import (
    COMPARISON_DOCUMENT_TYPES,
    get_latest_discrepancy_report,
    latest_comparison_documents,
    process_document_for_discrepancies,
)
from app.services.customs_duties import calculate_customs_duty
from app.services.customs_readiness import (
    build_document_checklist,
    customs_duties_match,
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
        tariff_country=payload.tariff_country.strip().upper(),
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
    "/shipments/{shipment_id}/customs/checklist",
    response_model=CustomsDocumentChecklistResponse,
)
def get_customs_document_checklist(
    shipment_id: int,
    db: Session = Depends(get_db),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    direction = (
        shipment.customs_clearance.filing_type
        if shipment.customs_clearance
        else ("Export" if shipment.status == "Export Customs" else "Import")
    )
    return build_document_checklist(direction, shipment.documents)


@router.get(
    "/customs/tariffs",
    response_model=list[CustomsTariffRateResponse],
)
def list_customs_tariff_rates(
    country_code: str = "IN",
    hs_code: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(CustomsTariffRate).filter(
        CustomsTariffRate.country_code == country_code.strip().upper()
    )
    if hs_code is not None:
        query = query.filter(CustomsTariffRate.hs_code == hs_code.strip())
    return query.order_by(CustomsTariffRate.hs_code).all()


@router.post(
    "/customs/tariffs",
    response_model=CustomsTariffRateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_customs_tariff_rate(
    payload: CustomsTariffRateCreate,
    db: Session = Depends(get_db),
):
    tariff = CustomsTariffRate(**payload.model_dump())
    db.add(tariff)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A tariff rate already exists for this country and HS code",
        ) from error
    db.refresh(tariff)
    return tariff


@router.patch(
    "/customs/tariffs/{tariff_id}",
    response_model=CustomsTariffRateResponse,
)
def update_customs_tariff_rate(
    tariff_id: int,
    payload: CustomsTariffRateUpdate,
    db: Session = Depends(get_db),
):
    tariff = (
        db.query(CustomsTariffRate)
        .filter(CustomsTariffRate.id == tariff_id)
        .first()
    )
    if not tariff:
        raise HTTPException(status_code=404, detail="Tariff rate not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(tariff, field, value)
    db.commit()
    db.refresh(tariff)
    return tariff


def _customs_duty_summary(
    clearance: CustomsClearance,
    db: Session,
) -> dict:
    line_items = (
        db.query(CustomsDutyLineItem)
        .filter(
            CustomsDutyLineItem.customs_clearance_id == clearance.id
        )
        .order_by(CustomsDutyLineItem.id)
        .all()
    )
    estimated = sum(
        (Decimal(str(item.total_duty)) for item in line_items),
        start=Decimal("0.00"),
    )
    if clearance.duty_amount is None:
        challan_amount = None
    else:
        challan_amount = Decimal(str(clearance.duty_amount))
    return {
        "line_items": line_items,
        "estimated_duty_amount": estimated,
        "challan_duty_amount": challan_amount,
        "duties_matched": bool(line_items)
        and challan_amount is not None
        and abs(estimated - challan_amount) <= Decimal("0.01"),
    }


def _get_customs_clearance(
    shipment_id: int,
    db: Session,
) -> CustomsClearance:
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


@router.get(
    "/shipments/{shipment_id}/customs/duty-lines",
    response_model=CustomsDutySummary,
)
def list_customs_duty_lines(
    shipment_id: int,
    db: Session = Depends(get_db),
):
    return _customs_duty_summary(_get_customs_clearance(shipment_id, db), db)


@router.post(
    "/shipments/{shipment_id}/customs/duty-lines",
    response_model=CustomsDutySummary,
    status_code=status.HTTP_201_CREATED,
)
def calculate_customs_duty_line(
    shipment_id: int,
    payload: CustomsDutyLineItemCreate,
    db: Session = Depends(get_db),
):
    clearance = _get_customs_clearance(shipment_id, db)
    tariff = (
        db.query(CustomsTariffRate)
        .filter(
            CustomsTariffRate.country_code == clearance.tariff_country,
            CustomsTariffRate.hs_code == payload.hs_code,
        )
        .first()
    )
    if not tariff:
        raise HTTPException(
            status_code=404,
            detail=(
                f"No tariff rate found for HS code {payload.hs_code} "
                f"in {clearance.tariff_country}"
            ),
        )

    calculation = calculate_customs_duty(payload.assessable_value, tariff)
    line_item = CustomsDutyLineItem(
        customs_clearance_id=clearance.id,
        tariff_rate_id=tariff.id,
        hs_code=tariff.hs_code,
        description=payload.description or tariff.description,
        assessable_value=calculation["assessable_value"],
        bcd_rate_percent=tariff.bcd_rate_percent,
        gst_rate_percent=tariff.gst_rate_percent,
        cess_rate_percent=tariff.cess_rate_percent,
        bcd_amount=calculation["bcd_amount"],
        gst_amount=calculation["gst_amount"],
        cess_amount=calculation["cess_amount"],
        total_duty=calculation["total_duty"],
    )
    db.add(line_item)
    db.commit()
    return _customs_duty_summary(clearance, db)


@router.delete(
    "/shipments/{shipment_id}/customs/duty-lines/{line_item_id}",
    response_model=CustomsDutySummary,
)
def delete_customs_duty_line(
    shipment_id: int,
    line_item_id: int,
    db: Session = Depends(get_db),
):
    clearance = _get_customs_clearance(shipment_id, db)
    line_item = (
        db.query(CustomsDutyLineItem)
        .filter(
            CustomsDutyLineItem.id == line_item_id,
            CustomsDutyLineItem.customs_clearance_id == clearance.id,
        )
        .first()
    )
    if not line_item:
        raise HTTPException(status_code=404, detail="Duty line item not found")
    db.delete(line_item)
    db.commit()
    return _customs_duty_summary(clearance, db)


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
        if field == "tariff_country" and value is not None:
            value = value.strip().upper()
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
        status="Received",
        uploaded_by=payload.uploaded_by,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.patch(
    "/shipments/{shipment_id}/documents/{document_id}",
    response_model=ShipmentDocumentResponse,
)
def review_shipment_document(
    shipment_id: int,
    document_id: int,
    payload: ShipmentDocumentReview,
    db: Session = Depends(get_db),
):
    document = (
        db.query(ShipmentDocument)
        .filter(
            ShipmentDocument.id == document_id,
            ShipmentDocument.shipment_id == shipment_id,
        )
        .first()
    )
    if not document:
        raise HTTPException(status_code=404, detail="Shipment document not found")
    document.status = payload.status
    db.commit()
    db.refresh(document)
    return document


@router.post(
    "/shipments/{shipment_id}/documents/extract",
    response_model=DocumentExtractionResponse,
    status_code=status.HTTP_201_CREATED,
)
def ingest_and_extract_shipment_document(
    shipment_id: int,
    payload: DocumentExtractionRequest,
    employee: Employee = Depends(require_permission("customs.update")),
    db: Session = Depends(get_db),
):
    shipment = (
        db.query(Shipment)
        .join(Job, Shipment.job_id == Job.id)
        .filter(
            Shipment.id == shipment_id,
            Job.organization_id == employee.organization_id,
        )
        .first()
    )
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    extracted_fields = extract_document_fields(
        payload.doc_type, payload.extracted_text
    )
    if not extracted_fields and payload.doc_type not in COMPARISON_DOCUMENT_TYPES:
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
    if payload.doc_type == "Customs Challan" and not clearance:
        raise HTTPException(
            status_code=409,
            detail="Create a customs clearance record before ingesting its challan",
        )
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
    elif payload.doc_type == "Customs Challan" and clearance:
        if "duty_amount" in extracted_fields:
            clearance.duty_amount = extracted_fields["duty_amount"]
            updated_customs_fields.append("duty_amount")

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
    discrepancy_report = process_document_for_discrepancies(
        db,
        shipment_id,
        document,
        payload.extracted_text,
    )
    return {
        "document": document,
        "extracted_fields": extracted_fields,
        "updated_shipment_fields": sorted(updated_shipment_fields),
        "updated_customs_fields": sorted(updated_customs_fields),
        "discrepancy_analysis": discrepancy_report,
    }


@router.get(
    "/shipments/{shipment_id}/documents/discrepancies",
    response_model=DocumentDiscrepancyResponse,
)
def get_document_discrepancies(
    shipment_id: int,
    employee: Employee = Depends(require_permission("customs.view")),
    db: Session = Depends(get_db),
):
    shipment = (
        db.query(Shipment)
        .join(Job, Shipment.job_id == Job.id)
        .filter(
            Shipment.id == shipment_id,
            Job.organization_id == employee.organization_id,
        )
        .first()
    )
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    latest_by_type = latest_comparison_documents(db, shipment_id)
    latest_document_ids = sorted(
        document.id for document in latest_by_type.values()
    )
    report = get_latest_discrepancy_report(db, shipment_id)
    if report and report.document_ids == latest_document_ids:
        return report

    return DocumentDiscrepancyResponse(
        shipment_id=shipment_id,
        status="pending",
        summary="Waiting for extracted facts from all comparison documents.",
        missing_document_types=[
            doc_type
            for doc_type in COMPARISON_DOCUMENT_TYPES
            if (
                doc_type not in latest_by_type
                or not latest_by_type[doc_type].extracted_data
            )
        ],
        document_ids=latest_document_ids,
        findings=[],
        model_name=None,
        error_message=None,
        created_at=None,
    )


@router.post(
    "/shipments/{shipment_id}/documents/{document_id}/discrepancies/retry",
    response_model=DocumentDiscrepancyResponse,
)
def retry_document_discrepancy_extraction(
    shipment_id: int,
    document_id: int,
    payload: DiscrepancyFactsExtractionRequest,
    employee: Employee = Depends(require_permission("customs.update")),
    db: Session = Depends(get_db),
):
    shipment = (
        db.query(Shipment)
        .join(Job, Shipment.job_id == Job.id)
        .filter(
            Shipment.id == shipment_id,
            Job.organization_id == employee.organization_id,
        )
        .first()
    )
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    document = (
        db.query(ShipmentDocument)
        .filter(
            ShipmentDocument.id == document_id,
            ShipmentDocument.shipment_id == shipment_id,
        )
        .first()
    )
    if not document:
        raise HTTPException(status_code=404, detail="Shipment document not found")
    if document.doc_type not in COMPARISON_DOCUMENT_TYPES:
        raise HTTPException(
            status_code=422,
            detail="Discrepancy extraction supports Bill of Lading, "
            "Commercial Invoice, and Packing List documents",
        )

    report = process_document_for_discrepancies(
        db,
        shipment_id,
        document,
        payload.extracted_text,
    )
    if report is None:
        raise HTTPException(
            status_code=422,
            detail="Document type is not supported for discrepancy extraction",
        )
    return report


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

