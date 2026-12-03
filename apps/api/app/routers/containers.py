from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.auth import get_db, require_permission
from app.models.container import ShipmentContainer
from app.models.employee import Employee
from app.models.job import Job
from app.models.shipment import Shipment
from app.models.shipment_split import ShipmentSplitWorkItem
from app.models.timeline import TimelineEvent
from app.schemas.container import (
    ShipmentContainerCreate,
    ShipmentContainerResponse,
    ShipmentContainerUpdate,
)
from app.schemas.shipment_split import (
    ContainerSplitRequest,
    ContainerSplitResponse,
    ShipmentSplitWorkItemResponse,
)

router = APIRouter(tags=["containers & detention"])


@router.post(
    "/shipments/{shipment_id}/containers/{container_id}/split",
    response_model=ContainerSplitResponse,
    status_code=status.HTTP_201_CREATED,
)
def split_container_to_sub_shipment(
    shipment_id: int,
    container_id: int,
    payload: ContainerSplitRequest,
    employee: Employee = Depends(require_permission("job.create")),
    db: Session = Depends(get_db),
):
    parent = (
        db.query(Shipment)
        .join(Job, Shipment.job_id == Job.id)
        .filter(
            Shipment.id == shipment_id,
            Job.organization_id == employee.organization_id,
        )
        .with_for_update()
        .first()
    )
    if not parent:
        raise HTTPException(status_code=404, detail="Shipment not found")
    if parent.parent_shipment_id is not None:
        raise HTTPException(
            status_code=409,
            detail="Containers can only be split from a master shipment",
        )

    containers = (
        db.query(ShipmentContainer)
        .filter(ShipmentContainer.shipment_id == parent.id)
        .with_for_update()
        .all()
    )
    container = next(
        (item for item in containers if item.id == container_id),
        None,
    )
    if not container:
        raise HTTPException(
            status_code=404,
            detail="Container not found on this master shipment",
        )
    if len(containers) < 2:
        raise HTTPException(
            status_code=409,
            detail="The master shipment must retain at least one container",
        )

    child_reference_no = payload.child_reference_no.strip()
    existing_reference = (
        db.query(Shipment.id)
        .filter(Shipment.reference_no == child_reference_no)
        .first()
    )
    if existing_reference:
        raise HTTPException(
            status_code=409,
            detail=f"Shipment reference '{child_reference_no}' already exists",
        )

    now = datetime.utcnow()
    child = Shipment(
        job_id=parent.job_id,
        parent_shipment_id=parent.id,
        reference_no=child_reference_no,
        status=parent.status,
        exception_previous_status=parent.exception_previous_status,
        mode=parent.mode,
        origin=parent.origin,
        destination=parent.destination,
        etd=parent.etd,
        eta=parent.eta,
        carrier=parent.carrier,
        vessel=parent.vessel,
        voyage_no=parent.voyage_no,
        bl=payload.house_bl.strip(),
        container_count=1,
        container_type=container.container_type,
        weight=payload.weight,
        volume=payload.volume,
        commodity=parent.commodity,
        incoterm=parent.incoterm,
    )
    db.add(child)
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail=f"Shipment reference '{child_reference_no}' already exists",
        ) from error

    container.shipment_id = child.id
    parent.container_count = len(containers) - 1
    remaining_types = {
        item.container_type for item in containers if item.id != container.id
    }
    parent.container_type = (
        next(iter(remaining_types)) if len(remaining_types) == 1 else None
    )

    work_item = ShipmentSplitWorkItem(
        parent_shipment_id=parent.id,
        child_shipment_id=child.id,
        container_id=container.id,
        reason=payload.reason,
        status="Completed",
        notes=payload.notes,
        requested_by_employee_id=employee.id,
        created_at=now,
        completed_at=now,
    )
    actor = f"employee:{employee.id}"
    db.add_all(
        [
            work_item,
            TimelineEvent(
                shipment_id=parent.id,
                stage=parent.status,
                title="Container moved to a sub-shipment",
                description=(
                    f"Container {container.container_number} moved to "
                    f"{child.reference_no} ({payload.reason})."
                ),
                actor=actor,
                occurred_at=now,
            ),
            TimelineEvent(
                shipment_id=child.id,
                stage=child.status,
                title="Sub-shipment created from master",
                description=(
                    f"Created from {parent.reference_no} for container "
                    f"{container.container_number} ({payload.reason})."
                ),
                actor=actor,
                occurred_at=now,
            ),
        ]
    )
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The split conflicts with an existing shipment reference or record",
        ) from error

    for model in (parent, child, container, work_item):
        db.refresh(model)
    return {
        "work_item": work_item,
        "parent_shipment": parent,
        "child_shipment": child,
        "container": container,
    }


@router.get(
    "/shipments/{shipment_id}/split-work-items",
    response_model=list[ShipmentSplitWorkItemResponse],
)
def get_shipment_split_work_items(
    shipment_id: int,
    employee: Employee = Depends(require_permission("job.view")),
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

    return (
        db.query(ShipmentSplitWorkItem)
        .filter(
            or_(
                ShipmentSplitWorkItem.parent_shipment_id == shipment_id,
                ShipmentSplitWorkItem.child_shipment_id == shipment_id,
            )
        )
        .order_by(ShipmentSplitWorkItem.created_at.desc())
        .all()
    )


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

