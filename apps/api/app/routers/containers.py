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

    # Compute last free date automatically if discharge_date is provided and last_free_date is not
    last_free = payload.last_free_date
    if payload.discharge_date and not last_free:
        last_free = payload.discharge_date + timedelta(days=payload.free_days)

    container = ShipmentContainer(
        shipment_id=shipment_id,
        container_number=payload.container_number.strip().upper(),
        seal_number=payload.seal_number,
        container_type=payload.container_type,
        tare_weight=payload.tare_weight,
        payload_weight=payload.payload_weight,
        free_days=payload.free_days,
        discharge_date=payload.discharge_date,
        last_free_date=last_free,
        gated_out_date=payload.gated_out_date,
        empty_return_date=payload.empty_return_date,
        return_depot=payload.return_depot,
        status=payload.status,
        daily_detention_rate=payload.daily_detention_rate,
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

    for field, val in update_data.items():
        setattr(container, field, val)

    # Recompute last free date if discharge date or free days changed
    if container.discharge_date and not container.last_free_date:
        container.last_free_date = container.discharge_date + timedelta(days=container.free_days)

    db.commit()
    db.refresh(container)
    return container

