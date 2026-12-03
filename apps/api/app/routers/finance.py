from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.auth import get_db
from app.models.finance import ShipmentChargeItem, ShipmentInvoice
from app.models.shipment import Shipment
from app.schemas.finance import (
    FinancialSummary,
    ShipmentChargeItemCreate,
    ShipmentChargeItemResponse,
    ShipmentInvoiceCreate,
    ShipmentInvoiceResponse,
)

router = APIRouter(tags=["finance & billing"])


@router.post(
    "/shipments/{shipment_id}/charges",
    response_model=ShipmentChargeItemResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_charge_item(
    shipment_id: int,
    payload: ShipmentChargeItemCreate,
    db: Session = Depends(get_db),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    charge = ShipmentChargeItem(
        shipment_id=shipment_id,
        invoice_id=payload.invoice_id,
        category=payload.category,
        description=payload.description,
        currency=payload.currency,
        buy_amount=payload.cost_amount,
        sell_amount=payload.sell_amount,
        is_disbursement=payload.is_disbursement,
        taxable=payload.taxable,
        tax_rate_percent=payload.tax_rate_percent,
    )
    db.add(charge)
    db.commit()
    db.refresh(charge)
    return charge


@router.get(
    "/shipments/{shipment_id}/charges",
    response_model=list[ShipmentChargeItemResponse],
)
def get_charge_items(
    shipment_id: int,
    db: Session = Depends(get_db),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    return (
        db.query(ShipmentChargeItem)
        .filter(ShipmentChargeItem.shipment_id == shipment_id)
        .order_by(ShipmentChargeItem.created_at.asc())
        .all()
    )


@router.get(
    "/shipments/{shipment_id}/financial-summary",
    response_model=FinancialSummary,
)
def get_financial_summary(
    shipment_id: int,
    db: Session = Depends(get_db),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    charges = (
        db.query(ShipmentChargeItem)
        .filter(ShipmentChargeItem.shipment_id == shipment_id)
        .all()
    )

    invoices = (
        db.query(ShipmentInvoice)
        .filter(ShipmentInvoice.shipment_id == shipment_id)
        .all()
    )

    total_revenue = sum(c.sell_amount for c in charges)
    total_cost = sum(c.buy_amount for c in charges)
    gross_profit = total_revenue - total_cost
    margin_pct = (gross_profit / total_revenue * 100.0) if total_revenue > 0 else 0.0
    tax_collected = sum(c.tax_amount for c in charges)

    total_invoiced = sum(
        inv.total_amount for inv in invoices if inv.status != "Cancelled"
    )
    total_paid = sum(inv.total_amount for inv in invoices if inv.status == "Paid")
    outstanding = total_invoiced - total_paid

    return FinancialSummary(
        currency="USD",
        total_revenue=round(total_revenue, 2),
        total_cost=round(total_cost, 2),
        gross_profit=round(gross_profit, 2),
        margin_percentage=round(margin_pct, 1),
        tax_collected=round(tax_collected, 2),
        total_invoiced=round(total_invoiced, 2),
        total_paid=round(total_paid, 2),
        outstanding_balance=round(outstanding, 2),
    )


@router.post(
    "/shipments/{shipment_id}/invoices",
    response_model=ShipmentInvoiceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_invoice(
    shipment_id: int,
    payload: ShipmentInvoiceCreate,
    charge_item_ids: list[int] | None = Query(default=None),
    db: Session = Depends(get_db),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    # Calculate invoice total from linked charges or 0
    charges_query = db.query(ShipmentChargeItem).filter(
        ShipmentChargeItem.shipment_id == shipment_id
    )
    if charge_item_ids:
        charges_query = charges_query.filter(ShipmentChargeItem.id.in_(charge_item_ids))
    charges = charges_query.all()
    total = sum(c.sell_amount + c.tax_amount for c in charges)

    invoice = ShipmentInvoice(
        shipment_id=shipment_id,
        invoice_number=payload.invoice_number.strip().upper(),
        currency=payload.currency,
        total_amount=round(total, 2),
        status="Issued",
        issued_date=datetime.utcnow(),
        due_date=payload.due_date,
        notes=payload.notes,
    )
    db.add(invoice)
    db.flush()

    for c in charges:
        c.invoice_id = invoice.id

    db.commit()
    db.refresh(invoice)
    return invoice


@router.get(
    "/shipments/{shipment_id}/invoices",
    response_model=list[ShipmentInvoiceResponse],
)
def get_invoices(
    shipment_id: int,
    db: Session = Depends(get_db),
):
    shipment = db.query(Shipment).filter(Shipment.id == shipment_id).first()
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")

    return (
        db.query(ShipmentInvoice)
        .filter(ShipmentInvoice.shipment_id == shipment_id)
        .order_by(ShipmentInvoice.created_at.desc())
        .all()
    )


@router.patch(
    "/shipments/{shipment_id}/invoices/{invoice_id}/pay",
    response_model=ShipmentInvoiceResponse,
)
def mark_invoice_paid(
    shipment_id: int,
    invoice_id: int,
    db: Session = Depends(get_db),
):
    invoice = (
        db.query(ShipmentInvoice)
        .filter(
            ShipmentInvoice.id == invoice_id,
            ShipmentInvoice.shipment_id == shipment_id,
        )
        .first()
    )
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    invoice.status = "Paid"
    invoice.paid_date = datetime.utcnow()
    db.commit()
    db.refresh(invoice)
    return invoice

