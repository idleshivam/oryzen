from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.auth import get_db, require_permission
from app.models.customer import Customer
from app.models.employee import Employee
from app.models.freight_quote import FreightQuote, FreightRateCard
from app.schemas.freight_quote import (
    FreightQuoteCreate,
    FreightQuoteResponse,
    FreightRateCardCreate,
    FreightRateCardResponse,
    FreightRateCardUpdate,
)
from app.services.freight_quotes import (
    build_rate_snapshot,
    calculate_rate_card_totals,
    current_date,
    make_quote_number,
    quote_expiration,
    render_quote_pdf,
)


router = APIRouter(tags=["commercial quotations"])
RATE_COST_FIELDS = (
    "freight_cost",
    "origin_thc_cost",
    "destination_thc_cost",
    "cha_fee_cost",
    "transport_cost",
)
NULLABLE_RATE_CARD_FIELDS = {"valid_until", "transit_days", "notes"}


@router.post(
    "/rate-cards",
    response_model=FreightRateCardResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_freight_rate_card(
    payload: FreightRateCardCreate,
    employee: Employee = Depends(require_permission("job.create")),
    db: Session = Depends(get_db),
):
    rate_card = FreightRateCard(
        organization_id=employee.organization_id,
        **payload.model_dump(),
    )
    db.add(rate_card)
    db.commit()
    db.refresh(rate_card)
    return rate_card


@router.get(
    "/rate-cards",
    response_model=list[FreightRateCardResponse],
)
def list_freight_rate_cards(
    origin: str | None = Query(default=None, min_length=2, max_length=255),
    destination: str | None = Query(default=None, min_length=2, max_length=255),
    transport_mode: str | None = Query(default=None),
    currency: str | None = Query(default=None, min_length=3, max_length=3),
    active_only: bool = Query(default=True),
    employee: Employee = Depends(require_permission("job.view")),
    db: Session = Depends(get_db),
):
    query = db.query(FreightRateCard).filter(
        FreightRateCard.organization_id == employee.organization_id
    )
    if origin:
        query = query.filter(func.lower(FreightRateCard.origin) == origin.strip().lower())
    if destination:
        query = query.filter(
            func.lower(FreightRateCard.destination) == destination.strip().lower()
        )
    if transport_mode:
        query = query.filter(FreightRateCard.transport_mode == transport_mode)
    if currency:
        query = query.filter(FreightRateCard.currency == currency.upper())
    if active_only:
        query = query.filter(FreightRateCard.is_active.is_(True))
    return query.order_by(
        FreightRateCard.origin.asc(),
        FreightRateCard.destination.asc(),
        FreightRateCard.transport_mode.asc(),
        FreightRateCard.carrier.asc(),
    ).all()


@router.patch(
    "/rate-cards/{rate_card_id}",
    response_model=FreightRateCardResponse,
)
def update_freight_rate_card(
    rate_card_id: int,
    payload: FreightRateCardUpdate,
    employee: Employee = Depends(require_permission("job.create")),
    db: Session = Depends(get_db),
):
    rate_card = (
        db.query(FreightRateCard)
        .filter(
            FreightRateCard.id == rate_card_id,
            FreightRateCard.organization_id == employee.organization_id,
        )
        .first()
    )
    if not rate_card:
        raise HTTPException(status_code=404, detail="Freight rate card not found")

    updates = payload.model_dump(exclude_unset=True)
    invalid_nulls = [
        field
        for field, value in updates.items()
        if value is None and field not in NULLABLE_RATE_CARD_FIELDS
    ]
    if invalid_nulls:
        raise HTTPException(
            status_code=422,
            detail=f"These rate card fields cannot be null: {', '.join(invalid_nulls)}",
        )
    for field, value in updates.items():
        setattr(rate_card, field, value)

    if rate_card.valid_until and rate_card.valid_until < rate_card.valid_from:
        raise HTTPException(
            status_code=422,
            detail="valid_until must be on or after valid_from",
        )
    if sum(
        (Decimal(str(getattr(rate_card, field))) for field in RATE_COST_FIELDS),
        Decimal("0.00"),
    ) <= 0:
        raise HTTPException(
            status_code=422,
            detail="At least one rate component must be greater than zero",
        )

    db.commit()
    db.refresh(rate_card)
    return rate_card


@router.post(
    "/quotes",
    response_model=FreightQuoteResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_freight_quote(
    payload: FreightQuoteCreate,
    employee: Employee = Depends(require_permission("job.create")),
    db: Session = Depends(get_db),
):
    customer = (
        db.query(Customer)
        .filter(
            Customer.id == payload.customer_id,
            Customer.organization_id == employee.organization_id,
        )
        .first()
    )
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    today = current_date()
    rate_cards = (
        db.query(FreightRateCard)
        .filter(
            FreightRateCard.organization_id == employee.organization_id,
            func.lower(FreightRateCard.origin) == payload.origin.lower(),
            func.lower(FreightRateCard.destination) == payload.destination.lower(),
            FreightRateCard.transport_mode == payload.transport_mode,
            FreightRateCard.currency == payload.currency,
            FreightRateCard.is_active.is_(True),
            FreightRateCard.valid_from <= today,
            or_(
                FreightRateCard.valid_until.is_(None),
                FreightRateCard.valid_until >= today,
            ),
        )
        .all()
    )
    if not rate_cards:
        raise HTTPException(
            status_code=404,
            detail="No active, valid rate card matches this lane, mode, and currency",
        )

    def candidate_key(rate_card: FreightRateCard):
        total_cost = sum(
            (Decimal(str(getattr(rate_card, field))) for field in RATE_COST_FIELDS),
            Decimal("0.00"),
        )
        return (
            total_cost,
            rate_card.transit_days if rate_card.transit_days is not None else 10_000,
            -rate_card.valid_from.toordinal(),
            rate_card.carrier.casefold(),
        )

    selected_rate = min(rate_cards, key=candidate_key)
    margin_percent = (
        payload.margin_percent
        if payload.margin_percent is not None
        else selected_rate.margin_percent
    )
    total_cost, total_sell, line_items = calculate_rate_card_totals(
        selected_rate,
        margin_percent,
    )
    quote = FreightQuote(
        organization_id=employee.organization_id,
        customer_id=customer.id,
        rate_card_id=selected_rate.id,
        created_by_employee_id=employee.id,
        quote_number=make_quote_number(),
        customer_name=customer.name,
        customer_address=customer.address,
        customer_email=customer.email,
        origin=payload.origin,
        destination=payload.destination,
        transport_mode=payload.transport_mode,
        carrier=selected_rate.carrier,
        currency=selected_rate.currency,
        transit_days=selected_rate.transit_days,
        margin_percent=margin_percent,
        total_cost=total_cost,
        total_sell=total_sell,
        rate_snapshot=build_rate_snapshot(selected_rate),
        line_items=line_items,
        status="Issued",
        valid_until=quote_expiration(payload.valid_for_days),
        notes=payload.notes,
    )
    db.add(quote)
    db.commit()
    db.refresh(quote)
    return quote


@router.get(
    "/quotes",
    response_model=list[FreightQuoteResponse],
)
def list_freight_quotes(
    customer_id: int | None = Query(default=None, gt=0),
    quote_status: str | None = Query(default=None, max_length=20),
    employee: Employee = Depends(require_permission("job.view")),
    db: Session = Depends(get_db),
):
    query = db.query(FreightQuote).filter(
        FreightQuote.organization_id == employee.organization_id
    )
    if customer_id is not None:
        query = query.filter(FreightQuote.customer_id == customer_id)
    if quote_status:
        query = query.filter(FreightQuote.status == quote_status)
    return query.order_by(FreightQuote.created_at.desc()).all()


@router.get(
    "/quotes/{quote_id}",
    response_model=FreightQuoteResponse,
)
def get_freight_quote(
    quote_id: int,
    employee: Employee = Depends(require_permission("job.view")),
    db: Session = Depends(get_db),
):
    quote = (
        db.query(FreightQuote)
        .filter(
            FreightQuote.id == quote_id,
            FreightQuote.organization_id == employee.organization_id,
        )
        .first()
    )
    if not quote:
        raise HTTPException(status_code=404, detail="Freight quote not found")
    return quote


@router.get("/quotes/{quote_id}/pdf")
def download_freight_quote_pdf(
    quote_id: int,
    employee: Employee = Depends(require_permission("job.view")),
    db: Session = Depends(get_db),
):
    quote = (
        db.query(FreightQuote)
        .filter(
            FreightQuote.id == quote_id,
            FreightQuote.organization_id == employee.organization_id,
        )
        .first()
    )
    if not quote:
        raise HTTPException(status_code=404, detail="Freight quote not found")

    return Response(
        content=render_quote_pdf(quote),
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{quote.quote_number}.pdf"'
            ),
            "Cache-Control": "no-store",
        },
    )
