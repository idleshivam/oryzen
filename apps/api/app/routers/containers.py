from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import get_db
from app.models.container import ShipmentContainer
from app.models.shipment import Shipment
from app.schemas.container import (
    ShipmentContainerCreate,
    ShipmentContainerResponse,
    ShipmentContainerUpdate,
)

router = APIRouter(tags=["containers & detention"])


@router.post(
    "/shipments/{shipment_id}/containers",
    response_model=ShipmentContainerResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_shipment_container(
    shipment_id: int,
    payload: ShipmentContainerCreate,
    db: Session = Depends(get_db),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    demurrage_free_until = (
        payload.demurrage_free_until
        or payload.last_free_date
        or (
            payload.discharge_date + timedelta(days=payload.free_days)
            if payload.discharge_date
            else None
        )
    )
    detention_free_until = payload.detention_free_until
    if (
        detention_free_until is None
        and payload.gated_out_date
        and payload.detention_free_days is not None
    ):
        detention_free_until = payload.gated_out_date + timedelta(
            days=payload.detention_free_days
        )

    container = ShipmentContainer(
        shipment_id=shipment_id,
        container_number=payload.container_number.strip().upper(),
        seal_number=payload.seal_number,
        container_type=payload.container_type,
        tare_weight=payload.tare_weight,
        payload_weight=payload.payload_weight,
        free_days=payload.free_days,
        discharge_date=payload.discharge_date,
        last_free_date=demurrage_free_until,
        demurrage_free_until=demurrage_free_until,
        daily_demurrage_rate=payload.daily_demurrage_rate,
        detention_free_days=payload.detention_free_days,
        detention_free_until=detention_free_until,
        gated_out_date=payload.gated_out_date,
        empty_return_date=payload.empty_return_date,
        return_depot=payload.return_depot,
        status=payload.status,
        daily_detention_rate=payload.daily_detention_rate,
        rate_currency=payload.rate_currency.upper(),
    )

    db.add(container)
    db.commit()
    db.refresh(container)
    return container


@router.get(
    "/shipments/{shipment_id}/containers",
    response_model=list[ShipmentContainerResponse],
)
def get_shipment_containers(
    shipment_id: int,
    db: Session = Depends(get_db),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    return (
        db.query(ShipmentContainer)
        .filter(ShipmentContainer.shipment_id == shipment_id)
        .order_by(ShipmentContainer.created_at.asc())
        .all()
    )


@router.patch(
    "/shipments/{shipment_id}/containers/{container_id}",
    response_model=ShipmentContainerResponse,
)
def update_shipment_container(
    shipment_id: int,
    container_id: int,
    payload: ShipmentContainerUpdate,
    db: Session = Depends(get_db),
):
    container = (
        db.query(ShipmentContainer)
        .filter(
            ShipmentContainer.id == container_id,
            ShipmentContainer.shipment_id == shipment_id,
        )
        .first()
    )
    if not container:
        raise HTTPException(status_code=404, detail="Container not found")

    update_data = payload.model_dump(exclude_unset=True)
    if "container_number" in update_data and update_data["container_number"]:
        update_data["container_number"] = update_data["container_number"].strip().upper()
    if "rate_currency" in update_data and update_data["rate_currency"]:
        update_data["rate_currency"] = update_data["rate_currency"].strip().upper()

    explicit_demurrage_deadline = (
        "demurrage_free_until" in update_data or "last_free_date" in update_data
    )
    explicit_detention_deadline = "detention_free_until" in update_data
    previous_detention_deadline = container.detention_free_until
    detention_deadline_was_derived = (
        container.gated_out_date is not None
        and container.detention_free_days is not None
        and previous_detention_deadline
        == container.gated_out_date
        + timedelta(days=container.detention_free_days)
    )
    for field, val in update_data.items():
        setattr(container, field, val)

    if "last_free_date" in update_data and "demurrage_free_until" not in update_data:
        container.demurrage_free_until = update_data["last_free_date"]
    elif "demurrage_free_until" in update_data:
        container.last_free_date = update_data["demurrage_free_until"]
    elif not explicit_demurrage_deadline and (
        "discharge_date" in update_data or "free_days" in update_data
    ):
        container.demurrage_free_until = (
            container.discharge_date + timedelta(days=container.free_days)
            if container.discharge_date
            else None
        )
        container.last_free_date = container.demurrage_free_until

    if not explicit_detention_deadline and (
        "detention_free_days" in update_data
        or (
            "gated_out_date" in update_data
            and (
                previous_detention_deadline is None
                or detention_deadline_was_derived
            )
        )
    ):
        container.detention_free_until = (
            container.gated_out_date
            + timedelta(days=container.detention_free_days)
            if container.gated_out_date and container.detention_free_days is not None
            else None
        )

    db.commit()
    db.refresh(container)
    return container

