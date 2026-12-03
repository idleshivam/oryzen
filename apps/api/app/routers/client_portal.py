import hashlib
import secrets
from datetime import datetime, timedelta
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session, selectinload

from app.core.auth import get_db, require_permission
from app.models.client_portal import ShipmentShareToken
from app.models.employee import Employee
from app.models.job import Job
from app.models.shipment import Shipment
from app.models.timeline import TimelineEvent
from app.schemas.client_portal import (
    PublicTrackingResponse,
    TrackingLinkCreate,
    TrackingLinkResponse,
)


router = APIRouter(tags=["client tracking portal"])
CUSTOMS_DOCUMENT_TYPES = {
    "bill of entry",
    "shipping bill",
    "customs challan",
    "customs clearance",
    "out of charge",
    "out of charge certificate",
}
PUBLIC_TRACKING_TITLES = {
    "Port gate-in recorded",
    "Vessel departure recorded",
    "Container discharge recorded",
    "Container gate-out recorded",
    "Empty container return recorded",
}
PUBLIC_SHIPMENT_STATUSES = {
    "Draft",
    "Booking Confirmed",
    "Cargo Received",
    "Export Customs",
    "Customs Filing Pending",
    "At Port",
    "Import Customs",
    "Cleared",
    "Gate-in Pending",
    "In Transit",
    "Out for Delivery",
    "Delivered",
}
PUBLIC_CONTAINER_STATUSES = {
    "Onboard Vessel",
    "Gated In at Port",
    "Discharged at Port",
    "Gated Out to CFS",
    "At Consignee Facility",
    "Returned Empty",
    "Detention Risk",
}


def _get_owned_shipment(
    shipment_id: int,
    employee: Employee,
    db: Session,
) -> Shipment:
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
    return shipment


@router.post(
    "/shipments/{shipment_id}/tracking-link",
    response_model=TrackingLinkResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_tracking_link(
    shipment_id: int,
    payload: TrackingLinkCreate,
    response: Response,
    employee: Employee = Depends(require_permission("shipment.update")),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    shipment = _get_owned_shipment(shipment_id, employee, db)
    now = datetime.utcnow()
    expires_at = now + timedelta(days=payload.expires_in_days)

    db.query(ShipmentShareToken).filter(
        ShipmentShareToken.shipment_id == shipment.id,
        ShipmentShareToken.revoked_at.is_(None),
    ).update(
        {"revoked_at": now},
        synchronize_session=False,
    )

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    db.add(
        ShipmentShareToken(
            shipment_id=shipment.id,
            created_by_employee_id=employee.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
    )
    db.commit()
    return {
        "token": raw_token,
        "tracking_path": f"/track/{raw_token}",
        "expires_at": expires_at,
    }


@router.delete(
    "/shipments/{shipment_id}/tracking-link",
    status_code=status.HTTP_204_NO_CONTENT,
)
def revoke_tracking_links(
    shipment_id: int,
    employee: Employee = Depends(require_permission("shipment.update")),
    db: Session = Depends(get_db),
):
    shipment = _get_owned_shipment(shipment_id, employee, db)
    db.query(ShipmentShareToken).filter(
        ShipmentShareToken.shipment_id == shipment.id,
        ShipmentShareToken.revoked_at.is_(None),
    ).update(
        {"revoked_at": datetime.utcnow()},
        synchronize_session=False,
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/public/tracking/{token}",
    response_model=PublicTrackingResponse,
)
def get_public_tracking(
    token: str,
    response: Response,
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store, private"
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = datetime.utcnow()
    share = (
        db.query(ShipmentShareToken)
        .filter(
            ShipmentShareToken.token_hash == token_hash,
            ShipmentShareToken.revoked_at.is_(None),
            ShipmentShareToken.expires_at > now,
        )
        .first()
    )
    if not share:
        raise HTTPException(status_code=404, detail="Tracking link not found")

    shipment = (
        db.query(Shipment)
        .options(
            selectinload(Shipment.customs_clearance),
            selectinload(Shipment.documents),
            selectinload(Shipment.timeline_events),
            selectinload(Shipment.containers),
        )
        .filter(Shipment.id == share.shipment_id)
        .first()
    )
    if not shipment:
        raise HTTPException(status_code=404, detail="Tracking link not found")

    milestones = []
    for event in sorted(
        shipment.timeline_events,
        key=lambda item: (item.occurred_at, item.id),
    ):
        is_public_tracking_event = (
            event.actor == "system:tracking_webhook"
            and event.title in PUBLIC_TRACKING_TITLES
        )
        public_stage = (
            event.stage
            if event.stage in PUBLIC_SHIPMENT_STATUSES
            else "In Progress"
        )
        if event.actor == "system:tracking_webhook":
            if not is_public_tracking_event:
                continue
            title = event.title
        else:
            title = f"Shipment stage: {public_stage}"
        milestones.append(
            {
                "stage": public_stage,
                "title": title,
                "location": (
                    event.location
                    if is_public_tracking_event
                    else None
                ),
                "occurred_at": event.occurred_at,
            }
        )

    current_location = next(
        (
            event.location
            for event in sorted(
                shipment.timeline_events,
                key=lambda item: (item.occurred_at, item.id),
                reverse=True,
            )
            if (
                event.actor == "system:tracking_webhook"
                and event.title in PUBLIC_TRACKING_TITLES
                and event.location
            )
        ),
        None,
    )

    clearance = shipment.customs_clearance
    customs_is_cleared = bool(
        clearance
        and (
            clearance.out_of_charge_at is not None
            or clearance.status.casefold() == "out of charge"
        )
    )
    customs_documents = []
    if customs_is_cleared:
        customs_documents = [
            {
                "name": document.name,
                "doc_type": document.doc_type,
                "file_url": document.file_url,
            }
            for document in shipment.documents
            if document.status.casefold() in {"verified", "approved"}
            and document.doc_type.casefold() in CUSTOMS_DOCUMENT_TYPES
            and _is_download_url(document.file_url)
        ]

    return {
        "reference_no": shipment.reference_no,
        "status": (
            shipment.status
            if shipment.status in PUBLIC_SHIPMENT_STATUSES
            else "In Progress"
        ),
        "mode": shipment.mode,
        "origin": shipment.origin,
        "destination": shipment.destination,
        "etd": shipment.etd,
        "eta": shipment.eta,
        "carrier": shipment.carrier,
        "vessel": shipment.vessel,
        "voyage_no": shipment.voyage_no,
        "current_location": current_location,
        "milestones": milestones,
        "containers": [
            {
                "container_number": container.container_number,
                "status": (
                    container.status
                    if container.status in PUBLIC_CONTAINER_STATUSES
                    else "In transit"
                ),
                "discharge_date": container.discharge_date,
                "gated_out_date": container.gated_out_date,
                "empty_return_date": container.empty_return_date,
            }
            for container in shipment.containers
        ],
        "customs_documents": customs_documents,
    }


def _is_download_url(value: str) -> bool:
    parsed = urlsplit(value)
    if parsed.scheme.casefold() in {"http", "https"} and parsed.netloc:
        return True
    return not parsed.scheme and value.startswith("/") and not value.startswith("//")
