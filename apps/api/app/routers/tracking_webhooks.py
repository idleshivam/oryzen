import hashlib
import hmac
import json
import os
from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.auth import get_db
from app.models.container import ShipmentContainer
from app.models.shipment import Shipment
from app.models.timeline import TimelineEvent
from app.models.tracking import TrackingEvent
from app.routers.shipments import SHIPMENT_TRANSITIONS
from app.services.tracking_webhooks import (
    NormalizedTrackingEvent,
    normalize_tracking_payload,
)
from app.services.notification_manager import enqueue_shipment_status_alerts


router = APIRouter(tags=["carrier tracking integrations"])

EVENT_DETAILS = {
    "gate_in": ("Port gate-in recorded", "Gate-in Pending"),
    "vessel_departure": ("Vessel departure recorded", "In Transit"),
    "discharged": ("Container discharge recorded", "At Port"),
    "gate_out": ("Container gate-out recorded", None),
    "empty_returned": ("Empty container return recorded", None),
}
CONTAINER_EVENTS = {"gate_in", "discharged", "gate_out", "empty_returned"}


def _event_key(event: NormalizedTrackingEvent) -> str:
    if event.external_event_id:
        identity = f"id:{event.external_event_id}"
    else:
        identity = "|".join(
            (
                event.container_number or event.bill_of_lading or event.shipment_reference or "",
                event.normalized_event,
                event.event_code or "",
                event.occurred_at.isoformat(),
            )
        )
    return hashlib.sha256(
        f"{event.provider.casefold()}|{identity}".encode("utf-8")
    ).hexdigest()


def _resolve_shipment_and_container(
    event: NormalizedTrackingEvent,
    db: Session,
) -> tuple[Shipment, ShipmentContainer | None]:
    reference_candidates: list[Shipment] = []
    if event.shipment_reference or event.bill_of_lading:
        identifiers = []
        if event.shipment_reference:
            reference = event.shipment_reference.upper()
            identifiers.extend(
                [
                    func.upper(Shipment.reference_no) == reference,
                    func.upper(Shipment.bl) == reference,
                ]
            )
        if event.bill_of_lading:
            bl_number = event.bill_of_lading.upper()
            identifiers.append(func.upper(Shipment.bl) == bl_number)
        reference_candidates = db.query(Shipment).filter(or_(*identifiers)).all()
        if not reference_candidates:
            raise HTTPException(
                status_code=404,
                detail="Shipment reference or Bill of Lading not found",
            )

    container = None
    if event.container_number:
        containers = (
            db.query(ShipmentContainer)
            .filter(
                func.upper(ShipmentContainer.container_number)
                == event.container_number.upper()
            )
            .all()
        )
        if not containers:
            raise HTTPException(status_code=404, detail="Container not found")
        shipment_ids = {item.shipment_id for item in containers}
        if len(shipment_ids) > 1:
            raise HTTPException(
                status_code=409,
                detail="Container number matches more than one shipment",
            )
        container = containers[0]

    candidates_by_id = {shipment.id: shipment for shipment in reference_candidates}
    if container:
        if candidates_by_id and container.shipment_id not in candidates_by_id:
            raise HTTPException(
                status_code=409,
                detail="Shipment reference and container number identify different shipments",
            )
        shipment = candidates_by_id.get(container.shipment_id)
        if shipment is None:
            shipment = (
                db.query(Shipment)
                .filter(Shipment.id == container.shipment_id)
                .first()
            )
    elif len(candidates_by_id) == 1:
        shipment = next(iter(candidates_by_id.values()))
    elif len(candidates_by_id) > 1:
        raise HTTPException(
            status_code=409,
            detail="Tracking identifiers match more than one shipment; include a container number",
        )
    else:
        raise HTTPException(
            status_code=422,
            detail="Shipment reference, Bill of Lading, or container number is required",
        )

    if shipment is None:
        raise HTTPException(status_code=404, detail="Shipment not found")

    if event.normalized_event in CONTAINER_EVENTS and container is None:
        containers = (
            db.query(ShipmentContainer)
            .filter(ShipmentContainer.shipment_id == shipment.id)
            .all()
        )
        if len(containers) != 1:
            raise HTTPException(
                status_code=409,
                detail=(
                    "This event requires a container number when the shipment "
                    "does not have exactly one registered container"
                ),
            )
        container = containers[0]

    return shipment, container


def _apply_container_event(
    event: NormalizedTrackingEvent,
    container: ShipmentContainer | None,
    db: Session,
) -> None:
    if container is None:
        return

    if event.normalized_event == "discharged":
        if container.discharge_date is None:
            container.discharge_date = event.occurred_at
        if (
            container.demurrage_free_until is None
            and container.last_free_date is None
        ):
            deadline = event.occurred_at + timedelta(days=container.free_days)
            container.demurrage_free_until = deadline
            container.last_free_date = deadline
    elif event.normalized_event == "gate_out":
        if container.gated_out_date is None:
            container.gated_out_date = event.occurred_at
        if (
            container.detention_free_until is None
            and container.detention_free_days is not None
        ):
            container.detention_free_until = event.occurred_at + timedelta(
                days=container.detention_free_days
            )
    elif (
        event.normalized_event == "empty_returned"
        and container.empty_return_date is None
    ):
        container.empty_return_date = event.occurred_at

    latest_event_time = (
        db.query(func.max(TrackingEvent.occurred_at))
        .filter(TrackingEvent.container_id == container.id)
        .scalar()
    )
    if latest_event_time is None or event.occurred_at >= latest_event_time:
        container.status = {
            "gate_in": "Gated In at Port",
            "vessel_departure": "Onboard Vessel",
            "discharged": "Discharged at Port",
            "gate_out": "Gated Out to CFS",
            "empty_returned": "Returned Empty",
        }[event.normalized_event]


def _tracking_result(
    event: TrackingEvent,
    duplicate: bool,
) -> dict[str, Any]:
    return {
        "event_id": event.external_event_id,
        "provider": event.provider,
        "shipment_id": event.shipment_id,
        "container_id": event.container_id,
        "normalized_event": event.normalized_event,
        "shipment_status": event.resulting_status,
        "duplicate": duplicate,
    }


@router.post("/api/v1/integrations/tracking/webhook")
def ingest_tracking_webhook(
    payload: dict[str, Any],
    webhook_secret: str | None = Header(
        default=None,
        alias="X-Tracking-Webhook-Secret",
    ),
    db: Session = Depends(get_db),
):
    configured_secret = os.getenv("TRACKING_WEBHOOK_SECRET")
    if not configured_secret:
        raise HTTPException(
            status_code=503,
            detail="Tracking webhook is disabled until TRACKING_WEBHOOK_SECRET is configured",
        )
    if not webhook_secret or not hmac.compare_digest(
        webhook_secret,
        configured_secret,
    ):
        raise HTTPException(status_code=401, detail="Invalid tracking webhook secret")

    try:
        events = normalize_tracking_payload(payload)
    except (TypeError, ValueError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    prepared = []
    for event in events:
        key = _event_key(event)
        existing = (
            db.query(TrackingEvent)
            .filter(TrackingEvent.event_key == key)
            .first()
        )
        if existing:
            prepared.append((event, key, existing, None, None))
            continue
        shipment, container = _resolve_shipment_and_container(event, db)
        prepared.append((event, key, None, shipment, container))

    results = []
    for event, key, existing, shipment, container in prepared:
        if existing:
            results.append(_tracking_result(existing, duplicate=True))
            continue

        if shipment is None:
            raise HTTPException(
                status_code=500,
                detail="Resolved tracking event has no associated shipment",
            )
        previous_status = shipment.status
        title, target_status = EVENT_DETAILS[event.normalized_event]
        latest_tracking_time = (
            db.query(func.max(TrackingEvent.occurred_at))
            .filter(TrackingEvent.shipment_id == shipment.id)
            .scalar()
        )
        transitioned = (
            target_status is not None
            and target_status in SHIPMENT_TRANSITIONS.get(shipment.status, ())
            and (
                latest_tracking_time is None
                or event.occurred_at >= latest_tracking_time
            )
        )
        if transitioned:
            shipment.status = target_status

        _apply_container_event(event, container, db)
        event_description = (
            f"Automated tracking update from {event.provider}: "
            f"{event.event_code or event.event_name}."
        )
        if transitioned:
            event_description += f" Shipment advanced from {previous_status}."
        else:
            event_description += f" Shipment remains in {shipment.status}."

        tracking_event = TrackingEvent(
            provider=event.provider,
            external_event_id=event.external_event_id,
            event_key=key,
            shipment_id=shipment.id,
            container_id=container.id if container else None,
            event_code=event.event_code,
            event_name=event.event_name,
            normalized_event=event.normalized_event,
            occurred_at=event.occurred_at,
            location=event.location,
            payload=json.loads(json.dumps(event.raw_payload)),
            resulting_status=shipment.status,
        )
        db.add(tracking_event)
        timeline_event = TimelineEvent(
            shipment_id=shipment.id,
            stage=shipment.status,
            title=title,
            description=event_description,
            location=event.location,
            actor="system:tracking_webhook",
            occurred_at=event.occurred_at,
        )
        db.add(timeline_event)
        if transitioned and target_status is not None:
            db.flush()
            enqueue_shipment_status_alerts(
                db,
                shipment,
                timeline_event,
                previous_status,
                target_status,
                location=event.location,
            )

        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            duplicate = (
                db.query(TrackingEvent)
                .filter(TrackingEvent.event_key == key)
                .first()
            )
            if duplicate is None:
                raise
            results.append(_tracking_result(duplicate, duplicate=True))
            continue

        db.refresh(tracking_event)
        results.append(_tracking_result(tracking_event, duplicate=False))

    return {"count": len(results), "events": results}
