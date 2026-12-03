from datetime import datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.auth import get_db
from app.models.container import ShipmentContainer
from app.models.customs import CustomsClearance
from app.models.job import Job
from app.models.shipment import Shipment
from app.models.employee import Employee
from app.models.shipment_assignment import ShipmentAssignment
from app.models.timeline import TimelineEvent
from app.schemas.shipment import ShipmentCreate, ShipmentStatusTransition
from app.schemas.shipment_assignment import ShipmentAssignmentCreate
from app.services.container_clocks import (
    clock_escalation,
    clock_hours_remaining,
    clock_penalty_exposure,
)
from app.services.customs_readiness import (
    build_document_checklist,
    customs_are_cleared,
    customs_duties_match,
)
from app.services.notification_manager import enqueue_shipment_status_alerts

router = APIRouter()

SHIPMENT_TRANSITIONS = {
    "Draft": ("Customs Filing Pending",),
    "Booking Confirmed": ("Customs Filing Pending",),
    "Cargo Received": ("Customs Filing Pending",),
    "Export Customs": ("Customs Filing Pending",),
    "At Port": ("Import Customs",),
    "Import Customs": ("Cleared",),
    "Customs Filing Pending": ("Cleared",),
    "Cleared": ("Gate-in Pending",),
    "Gate-in Pending": ("In Transit",),
    "In Transit": ("At Port", "Delivered"),
    "Out for Delivery": ("Delivered",),
    "Delivered": (),
}


def allowed_shipment_transitions(shipment: Shipment) -> tuple[str, ...]:
    if shipment.status == "EXCEPTION_HOLD":
        previous_status = shipment.exception_previous_status
        if previous_status is None:
            return ()
        return tuple(
            dict.fromkeys(
                (previous_status, *SHIPMENT_TRANSITIONS.get(previous_status, ()))
            )
        )

    transitions = SHIPMENT_TRANSITIONS.get(shipment.status, ())
    if shipment.status != "Delivered":
        return (*transitions, "EXCEPTION_HOLD")
    return transitions


@router.patch("/shipments/{shipment_id}/status")
def transition_shipment(
    shipment_id: int,
    payload: ShipmentStatusTransition,
    db: Session = Depends(get_db),
):
    shipment = (
        db.query(Shipment)
        .options(
            selectinload(Shipment.customs_clearance).selectinload(
                CustomsClearance.duty_line_items
            ),
            selectinload(Shipment.documents),
        )
        .filter(Shipment.id == shipment_id)
        .first()
    )
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    allowed = allowed_shipment_transitions(shipment)
    if payload.status not in allowed:
        reported_allowed = (
            allowed
            if shipment.status == "EXCEPTION_HOLD"
            else SHIPMENT_TRANSITIONS.get(shipment.status, ())
        )
        raise HTTPException(
            status_code=409,
            detail={
                "message": f"Cannot transition shipment from '{shipment.status}' to '{payload.status}'",
                "allowed_transitions": list(reported_allowed),
            },
        )

    if payload.status == "Cleared" and not customs_are_cleared(
        shipment.customs_clearance,
        shipment.documents,
    ):
        raise HTTPException(
            status_code=409,
            detail=(
                "Customs clearance requires all direction-specific documents "
                "verified, calculated duties matched to the challan, and any "
                "assessed duty paid with Out of Charge recorded"
            ),
        )

    previous_status = shipment.status
    shipment.status = payload.status
    if payload.status == "EXCEPTION_HOLD":
        shipment.exception_previous_status = previous_status
    elif previous_status == "EXCEPTION_HOLD":
        shipment.exception_previous_status = None

    timeline_event = TimelineEvent(
        shipment_id=shipment.id,
        stage=payload.status,
        title=(
            "Shipment placed on exception hold"
            if payload.status == "EXCEPTION_HOLD"
            else f"Shipment moved to {payload.status}"
        ),
        description=payload.note or f"Previous status: {previous_status}",
        location=payload.location,
        occurred_at=datetime.utcnow(),
    )
    db.add(timeline_event)
    db.flush()
    enqueue_shipment_status_alerts(
        db,
        shipment,
        timeline_event,
        previous_status,
        payload.status,
        location=payload.location,
    )
    db.commit()
    return {
        "shipment_id": shipment.id,
        "previous_status": previous_status,
        "status": shipment.status,
        "allowed_transitions": list(allowed_shipment_transitions(shipment)),
    }


@router.get("/work-queue")
def get_work_queue(
    task_type: Literal[
        "customs_duty_unpaid",
        "customs_filing_pending",
        "gate_in_pending",
        "demurrage_expiring",
        "detention_expiring",
    ] | None = None,
    employee_id: int | None = None,
    db: Session = Depends(get_db),
):
    unpaid_duty_shipments = (
        db.query(CustomsClearance.shipment_id)
        .filter(
            CustomsClearance.duty_amount > 0,
            CustomsClearance.duty_paid_at.is_(None),
            func.lower(CustomsClearance.status).notin_(
                ["duty paid", "out of charge"]
            ),
        )
    )
    query = (
        db.query(Shipment)
        .options(
            selectinload(Shipment.customs_clearance).selectinload(
                CustomsClearance.duty_line_items
            ),
            selectinload(Shipment.assignments),
            selectinload(Shipment.documents),
        )
        .filter(
            or_(
                Shipment.status.in_(
                    [
                        "Customs Filing Pending",
                        "Export Customs",
                        "Import Customs",
                        "At Port",
                        "Gate-in Pending",
                    ]
                ),
                Shipment.id.in_(unpaid_duty_shipments),
            )
        )
    )
    if employee_id is not None:
        query = query.join(ShipmentAssignment).filter(
            ShipmentAssignment.employee_id == employee_id,
            ShipmentAssignment.status == "Active",
        )

    now = datetime.utcnow()
    cutoff = now + timedelta(hours=48)
    container_query = (
        db.query(ShipmentContainer)
        .join(ShipmentContainer.shipment)
        .options(joinedload(ShipmentContainer.shipment))
        .filter(
            or_(
                and_(
                    ShipmentContainer.demurrage_free_until.isnot(None),
                    ShipmentContainer.demurrage_free_until < cutoff,
                    ShipmentContainer.gated_out_date.is_(None),
                ),
                and_(
                    ShipmentContainer.detention_free_until.isnot(None),
                    ShipmentContainer.detention_free_until < cutoff,
                    ShipmentContainer.empty_return_date.is_(None),
                ),
            )
        )
    )
    if employee_id is not None:
        container_query = container_query.join(
            ShipmentAssignment,
            ShipmentAssignment.shipment_id == ShipmentContainer.shipment_id,
        ).filter(
            ShipmentAssignment.employee_id == employee_id,
            ShipmentAssignment.status == "Active",
        )

    tasks: list[dict] = []
    for shipment in query.distinct().all():
        clearance = shipment.customs_clearance
        if (
            clearance
            and clearance.duty_amount is not None
            and clearance.duty_amount > 0
            and clearance.duty_paid_at is None
            and clearance.status.casefold() not in {"duty paid", "out of charge"}
        ):
            tasks.append(
                {
                    "id": f"{shipment.id}:customs_duty_unpaid",
                    "task_type": "customs_duty_unpaid",
                    "action": "Customs duty unpaid",
                    "shipment_id": shipment.id,
                    "reference_no": shipment.reference_no,
                    "shipment_status": shipment.status,
                    "priority": "High",
                    "detail": f"Pay assessed customs duty of {clearance.duty_amount:g}",
                    "due_date": shipment.eta,
                }
            )

        if shipment.status in {
            "Customs Filing Pending",
            "Export Customs",
            "Import Customs",
            "At Port",
        }:
            checklist = build_document_checklist(
                clearance.filing_type
                if clearance
                else (
                    "Export" if shipment.status == "Export Customs" else "Import"
                ),
                shipment.documents,
            )
            needs_filing = (
                not clearance
                or clearance.status.casefold()
                not in {
                    "filed",
                    "assessment complete",
                    "duty paid",
                    "out of charge",
                }
            )
            duty_mismatch = not customs_duties_match(clearance)
            filing_details = []
            if checklist["missing_documents"]:
                filing_details.append(
                    "Verify required documents: "
                    + ", ".join(checklist["missing_documents"])
                )
            if duty_mismatch:
                filing_details.append(
                    "Calculate duties and match the Customs Challan"
                )
            if needs_filing:
                filing_details.append("Complete and submit the customs filing")
            if filing_details:
                detail = "; ".join(dict.fromkeys(filing_details))
                tasks.append(
                    {
                        "id": f"{shipment.id}:customs_filing_pending",
                        "task_type": "customs_filing_pending",
                        "action": "Customs filing pending",
                        "shipment_id": shipment.id,
                        "reference_no": shipment.reference_no,
                        "shipment_status": shipment.status,
                        "priority": "High",
                        "detail": detail,
                        "due_date": shipment.eta,
                    }
                )

        if shipment.status == "Gate-in Pending":
            tasks.append(
                {
                    "id": f"{shipment.id}:gate_in_pending",
                    "task_type": "gate_in_pending",
                    "action": "Gate-in pending",
                    "shipment_id": shipment.id,
                    "reference_no": shipment.reference_no,
                    "shipment_status": shipment.status,
                    "priority": "Medium",
                    "detail": "Record cargo gate-in to move the shipment into transit",
                    "due_date": shipment.etd,
                }
            )

    for container in container_query.distinct().all():
        shipment = container.shipment
        demurrage_deadline = (
            container.demurrage_free_until or container.last_free_date
        )
        demurrage_level = clock_escalation(
            demurrage_deadline, container.gated_out_date, now
        )
        if demurrage_level:
            tasks.append(
                {
                    "id": f"{container.id}:demurrage_expiring",
                    "task_type": "demurrage_expiring",
                    "action": "Gate out before demurrage",
                    "shipment_id": shipment.id,
                    "reference_no": shipment.reference_no,
                    "container_id": container.id,
                    "container_number": container.container_number,
                    "shipment_status": shipment.status,
                    "priority": demurrage_level.title(),
                    "escalation_level": demurrage_level,
                    "detail": (
                        f"Port free time expires in "
                        f"{clock_hours_remaining(demurrage_deadline, now=now):g} hours"
                        if demurrage_level == "WARNING"
                        else "Port free time has expired; gate out immediately"
                    ),
                    "due_date": demurrage_deadline,
                    "daily_penalty_rate": container.daily_demurrage_rate,
                    "rate_currency": container.rate_currency,
                    "penalty_exposure": clock_penalty_exposure(
                        demurrage_deadline,
                        container.daily_demurrage_rate,
                        container.gated_out_date,
                        now,
                    ),
                }
            )

        detention_level = clock_escalation(
            container.detention_free_until, container.empty_return_date, now
        )
        if detention_level:
            tasks.append(
                {
                    "id": f"{container.id}:detention_expiring",
                    "task_type": "detention_expiring",
                    "action": "Return empty container",
                    "shipment_id": shipment.id,
                    "reference_no": shipment.reference_no,
                    "container_id": container.id,
                    "container_number": container.container_number,
                    "shipment_status": shipment.status,
                    "priority": detention_level.title(),
                    "escalation_level": detention_level,
                    "detail": (
                        f"Carrier free time expires in "
                        f"{clock_hours_remaining(container.detention_free_until, now=now):g} hours"
                        if detention_level == "WARNING"
                        else "Carrier free time has expired; return the empty container immediately"
                    ),
                    "due_date": container.detention_free_until,
                    "daily_penalty_rate": container.daily_detention_rate,
                    "rate_currency": container.rate_currency,
                    "penalty_exposure": clock_penalty_exposure(
                        container.detention_free_until,
                        container.daily_detention_rate,
                        container.empty_return_date,
                        now,
                    ),
                }
            )

    if task_type is not None:
        tasks = [task for task in tasks if task["task_type"] == task_type]

    priority_rank = {
        "Critical": 0,
        "High": 1,
        "Warning": 2,
        "Medium": 3,
        "Low": 4,
    }
    tasks.sort(
        key=lambda task: (
            priority_rank[task["priority"]],
            task["due_date"].isoformat() if task["due_date"] else "9999",
            task["shipment_id"],
        )
    )
    return {"count": len(tasks), "tasks": tasks}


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

    existing_ref = (
        db.query(Shipment)
        .filter(Shipment.reference_no == shipment.reference_no.strip())
        .first()
    )

    if existing_ref:
        raise HTTPException(
            status_code=400,
            detail=f"Shipment reference '{shipment.reference_no}' already exists",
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
                "cargo_profile": shipment.job.cargo_profile if shipment.job else "Standard",
                "customer": {
                    "id": shipment.job.customer.id,
                    "name": shipment.job.customer.name,
                    "code": shipment.job.customer.code,
                } if shipment.job and shipment.job.customer else None,
                "assignments": [
                    {
                        "id": assignment.id,
                        "employee_id": assignment.employee_id,
                        "employee_name": assignment.employee.name if assignment.employee else "Unknown",
                        "status": assignment.status,
                    }
                    for assignment in shipment.assignments
                ],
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

    job = (
        db.query(Job)
        .filter(Job.id == shipment.job_id)
        .first()
    )

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found for shipment"
        )

    customer = job.customer

    if not customer:
        raise HTTPException(
            status_code=404,
            detail="Customer not found for shipment"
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
        "customer": {
            "id": customer.id,
            "name": customer.name,
            "code": customer.code,
            "contact": customer.contact,
            "email": customer.email,
            "phone": customer.phone,
            "address": customer.address,
            "account_manager": customer.account_manager,
        },
        "customs": {
            "id": shipment.customs_clearance.id,
            "filing_type": shipment.customs_clearance.filing_type,
            "tariff_country": shipment.customs_clearance.tariff_country,
            "document_number": shipment.customs_clearance.document_number,
            "filing_date": shipment.customs_clearance.filing_date,
            "port_code": shipment.customs_clearance.port_code,
            "customs_house": shipment.customs_clearance.customs_house,
            "status": shipment.customs_clearance.status,
            "assessable_value": shipment.customs_clearance.assessable_value,
            "duty_amount": shipment.customs_clearance.duty_amount,
            "estimated_duty_amount": round(
                sum(
                    float(line.total_duty)
                    for line in shipment.customs_clearance.duty_line_items
                ),
                2,
            ),
            "duties_matched": customs_duties_match(
                shipment.customs_clearance
            ),
            "duty_line_items": [
                {
                    "id": line.id,
                    "hs_code": line.hs_code,
                    "description": line.description,
                    "assessable_value": float(line.assessable_value),
                    "bcd_amount": float(line.bcd_amount),
                    "gst_amount": float(line.gst_amount),
                    "cess_amount": float(line.cess_amount),
                    "total_duty": float(line.total_duty),
                }
                for line in shipment.customs_clearance.duty_line_items
            ],
            "duty_paid_at": shipment.customs_clearance.duty_paid_at,
            "out_of_charge_at": shipment.customs_clearance.out_of_charge_at,
            "remarks": shipment.customs_clearance.remarks,
        } if shipment.customs_clearance else None,
        "customs_checklist": build_document_checklist(
            shipment.customs_clearance.filing_type
            if shipment.customs_clearance
            else ("Export" if shipment.status == "Export Customs" else "Import"),
            shipment.documents,
        ),
        "documents": [
            {
                "id": str(doc.id),
                "name": doc.name,
                "type": doc.doc_type,
                "file_url": doc.file_url,
                "size": doc.file_size or "—",
                "status": doc.status,
                "uploadedBy": doc.uploaded_by or "System",
                "uploadedAt": doc.uploaded_at.strftime("%Y-%m-%d %H:%M") if doc.uploaded_at else "—",
            }
            for doc in shipment.documents
        ],
        "timeline": [
            {
                "id": str(evt.id),
                "stage": evt.stage,
                "title": evt.title,
                "description": evt.description or "",
                "location": evt.location or "",
                "actor": evt.actor,
                "timestamp": evt.occurred_at.strftime("%b %d, %Y %H:%M") if evt.occurred_at else "—",
            }
            for evt in shipment.timeline_events
        ],
        "assignments": [
            {
                "id": assignment.id,
                "employee_id": assignment.employee_id,
                "employee_name": assignment.employee.name if assignment.employee else "Unknown",
                "status": assignment.status,
            }
            for assignment in shipment.assignments
        ],
        "containers": [
            {
                "id": str(c.id),
                "container_number": c.container_number,
                "seal_number": c.seal_number or "—",
                "container_type": c.container_type,
                "free_days": c.free_days,
                "discharge_date": c.discharge_date.strftime("%Y-%m-%d") if c.discharge_date else None,
                "last_free_date": c.last_free_date.strftime("%Y-%m-%d") if c.last_free_date else None,
                "demurrage_free_until": (
                    c.demurrage_free_until.strftime("%Y-%m-%d")
                    if c.demurrage_free_until
                    else None
                ),
                "daily_demurrage_rate": c.daily_demurrage_rate,
                "demurrage_penalty_exposure": clock_penalty_exposure(
                    c.demurrage_free_until or c.last_free_date,
                    c.daily_demurrage_rate,
                    c.gated_out_date,
                ),
                "demurrage_escalation": clock_escalation(
                    c.demurrage_free_until or c.last_free_date,
                    c.gated_out_date,
                ),
                "detention_free_days": c.detention_free_days,
                "detention_free_until": (
                    c.detention_free_until.strftime("%Y-%m-%d")
                    if c.detention_free_until
                    else None
                ),
                "detention_penalty_exposure": clock_penalty_exposure(
                    c.detention_free_until,
                    c.daily_detention_rate,
                    c.empty_return_date,
                ),
                "detention_escalation": clock_escalation(
                    c.detention_free_until,
                    c.empty_return_date,
                ),
                "status": c.status,
                "daily_rate": c.daily_detention_rate,
                "daily_detention_rate": c.daily_detention_rate,
                "rate_currency": c.rate_currency,
                "gated_out_date": (
                    c.gated_out_date.strftime("%Y-%m-%d")
                    if c.gated_out_date
                    else None
                ),
                "empty_return_date": (
                    c.empty_return_date.strftime("%Y-%m-%d")
                    if c.empty_return_date
                    else None
                ),
                "return_depot": c.return_depot or "—",
            }
            for c in shipment.containers
        ],
        "financials": {
            "total_revenue": round(sum(ch.sell_amount for ch in shipment.charges), 2),
            "total_cost": round(sum(ch.buy_amount for ch in shipment.charges), 2),
            "gross_profit": round(sum(ch.sell_amount for ch in shipment.charges) - sum(ch.buy_amount for ch in shipment.charges), 2),
            "margin_percentage": round(((sum(ch.sell_amount for ch in shipment.charges) - sum(ch.buy_amount for ch in shipment.charges)) / sum(ch.sell_amount for ch in shipment.charges) * 100.0) if sum(ch.sell_amount for ch in shipment.charges) > 0 else 0.0, 1),
            "tax_collected": round(sum(ch.tax_amount for ch in shipment.charges), 2),
            "invoices": [
                {
                    "id": str(inv.id),
                    "invoice_number": inv.invoice_number,
                    "amount": inv.total_amount,
                    "currency": inv.currency,
                    "status": inv.status,
                    "due_date": inv.due_date.strftime("%Y-%m-%d") if inv.due_date else "—",
                }
                for inv in shipment.invoices
            ],
            "charges": [
                {
                    "id": str(ch.id),
                    "category": ch.category,
                    "description": ch.description,
                    "cost_amount": ch.cost_amount,
                    "buy_amount": ch.buy_amount,
                    "sell_amount": ch.sell_amount,
                    "currency": ch.currency,
                    "is_disbursement": ch.is_disbursement,
                    "taxable": ch.taxable,
                    "tax_rate_percent": ch.tax_rate_percent,
                    "tax_amount": ch.tax_amount,
                }
                for ch in shipment.charges
            ],
        },
    }
@router.post("/shipments/{shipment_id}/assign")
def assign_shipment(
    shipment_id: int,
    assignment: ShipmentAssignmentCreate,
    db: Session = Depends(get_db)
):
    # ---------------------------------------------------------
    # 1. Find shipment
    # ---------------------------------------------------------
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

    # ---------------------------------------------------------
    # 2. Find the shipment's job
    # ---------------------------------------------------------
    job = (
        db.query(Job)
        .filter(Job.id == shipment.job_id)
        .first()
    )

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found for shipment"
        )

    # ---------------------------------------------------------
    # 3. Find employee being assigned
    # ---------------------------------------------------------
    employee = (
        db.query(Employee)
        .filter(Employee.id == assignment.employee_id)
        .first()
    )

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    # ---------------------------------------------------------
    # 4. Find employee assigning the shipment
    # ---------------------------------------------------------
    assigner = (
        db.query(Employee)
        .filter(Employee.id == assignment.assigned_by)
        .first()
    )

    if not assigner:
        raise HTTPException(
            status_code=404,
            detail="Assigning employee not found"
        )

    # ---------------------------------------------------------
    # 5. Tenant isolation
    # ---------------------------------------------------------
    if employee.organization_id != job.organization_id:
        raise HTTPException(
            status_code=403,
            detail="Employee does not belong to shipment organization"
        )

    if assigner.organization_id != job.organization_id:
        raise HTTPException(
            status_code=403,
            detail="Assigning employee does not belong to shipment organization"
        )

    # ---------------------------------------------------------
    # 6. Check for duplicate assignment
    # ---------------------------------------------------------
    existing_assignment = (
        db.query(ShipmentAssignment)
        .filter(
            ShipmentAssignment.shipment_id == shipment_id,
            ShipmentAssignment.employee_id == assignment.employee_id,
        )
        .first()
    )

    if existing_assignment:
        raise HTTPException(
            status_code=400,
            detail="Employee is already assigned to this shipment"
        )

    # ---------------------------------------------------------
    # 7. Create assignment
    # ---------------------------------------------------------
    new_assignment = ShipmentAssignment(
        shipment_id=shipment_id,
        employee_id=assignment.employee_id,
        assigned_by=assignment.assigned_by,
        status="Active",
    )

    db.add(new_assignment)
    db.commit()
    db.refresh(new_assignment)

    return {
        "message": "Employee assigned to shipment successfully",
        "assignment": {
            "id": new_assignment.id,
            "shipment_id": new_assignment.shipment_id,
            "employee_id": new_assignment.employee_id,
            "employee_name": employee.name,
            "assigned_by": new_assignment.assigned_by,
            "assigned_by_name": assigner.name,
            "status": new_assignment.status,
            "assigned_at": new_assignment.assigned_at,
        }
    }


@router.get("/shipments/{shipment_id}/assignments")
def get_shipment_assignments(
    shipment_id: int,
    db: Session = Depends(get_db)
):
    # ---------------------------------------------------------
    # 1. Verify shipment exists
    # ---------------------------------------------------------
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

    # ---------------------------------------------------------
    # 2. Get assignments
    # ---------------------------------------------------------
    assignments = (
        db.query(ShipmentAssignment)
        .filter(
            ShipmentAssignment.shipment_id == shipment_id
        )
        .all()
    )

    return {
        "shipment_id": shipment_id,
        "assignments": [
            {
                "id": assignment.id,
                "employee_id": assignment.employee_id,
                "employee_name": assignment.employee.name,
                "assigned_by": assignment.assigned_by,
                "assigned_by_name": assignment.assigner.name,
                "status": assignment.status,
                "assigned_at": assignment.assigned_at,
            }
            for assignment in assignments
        ]
    }


@router.delete(
    "/shipments/{shipment_id}/assignments/{employee_id}"
)
def remove_shipment_assignment(
    shipment_id: int,
    employee_id: int,
    db: Session = Depends(get_db)
):
    # ---------------------------------------------------------
    # Find assignment
    # ---------------------------------------------------------
    assignment = (
        db.query(ShipmentAssignment)
        .filter(
            ShipmentAssignment.shipment_id == shipment_id,
            ShipmentAssignment.employee_id == employee_id,
        )
        .first()
    )

    if not assignment:
        raise HTTPException(
            status_code=404,
            detail="Shipment assignment not found"
        )

    db.delete(assignment)
    db.commit()

    return {
        "message": "Employee removed from shipment successfully"
    }
