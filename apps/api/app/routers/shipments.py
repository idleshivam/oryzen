from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.job import Job
from app.models.shipment import Shipment
from app.models.employee import Employee
from app.models.shipment_assignment import ShipmentAssignment
from app.schemas.shipment import ShipmentCreate
from app.schemas.shipment_assignment import ShipmentAssignmentCreate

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
            "document_number": shipment.customs_clearance.document_number,
            "filing_date": shipment.customs_clearance.filing_date,
            "port_code": shipment.customs_clearance.port_code,
            "customs_house": shipment.customs_clearance.customs_house,
            "status": shipment.customs_clearance.status,
            "assessable_value": shipment.customs_clearance.assessable_value,
            "duty_amount": shipment.customs_clearance.duty_amount,
            "duty_paid_at": shipment.customs_clearance.duty_paid_at,
            "out_of_charge_at": shipment.customs_clearance.out_of_charge_at,
            "remarks": shipment.customs_clearance.remarks,
        } if shipment.customs_clearance else None,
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
                "status": c.status,
                "daily_rate": c.daily_detention_rate,
                "return_depot": c.return_depot or "—",
            }
            for c in shipment.containers
        ],
        "financials": {
            "total_revenue": round(sum(ch.sell_amount for ch in shipment.charges), 2),
            "total_cost": round(sum(ch.buy_amount for ch in shipment.charges), 2),
            "gross_profit": round(sum(ch.sell_amount for ch in shipment.charges) - sum(ch.buy_amount for ch in shipment.charges), 2),
            "margin_percentage": round(((sum(ch.sell_amount for ch in shipment.charges) - sum(ch.buy_amount for ch in shipment.charges)) / sum(ch.sell_amount for ch in shipment.charges) * 100.0) if sum(ch.sell_amount for ch in shipment.charges) > 0 else 0.0, 1),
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
                    "buy_amount": ch.buy_amount,
                    "sell_amount": ch.sell_amount,
                    "currency": ch.currency,
                    "is_disbursement": ch.is_disbursement,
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
