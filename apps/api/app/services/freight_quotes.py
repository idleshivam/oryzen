from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from html import escape
from io import BytesIO
from secrets import token_hex
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models.freight_quote import FreightRateCard, FreightQuote


CENT = Decimal("0.01")
RATE_COMPONENTS = (
    ("freight", "Freight", "freight_cost"),
    ("origin_thc", "Origin terminal handling", "origin_thc_cost"),
    ("destination_thc", "Destination terminal handling", "destination_thc_cost"),
    ("cha_fee", "Customs house agent", "cha_fee_cost"),
    ("transport", "Inland transport", "transport_cost"),
)


def current_date() -> date:
    return datetime.now(timezone.utc).date()


def calculate_rate_card_totals(
    rate_card: FreightRateCard,
    margin_percent: Decimal,
) -> tuple[Decimal, Decimal, list[dict[str, str]]]:
    line_items = []
    total_cost = Decimal("0.00")
    total_sell = Decimal("0.00")
    multiplier = Decimal("1") + margin_percent / Decimal("100")

    for code, description, attr_name in RATE_COMPONENTS:
        cost = Decimal(str(getattr(rate_card, attr_name))).quantize(CENT)
        total_cost += cost
        if cost <= 0:
            continue
        sell = (cost * multiplier).quantize(CENT, rounding=ROUND_HALF_UP)
        total_sell += sell
        line_items.append(
            {
                "code": code,
                "description": description,
                "cost_amount": str(cost),
                "sell_amount": str(sell),
            }
        )

    return (
        total_cost.quantize(CENT),
        total_sell.quantize(CENT),
        line_items,
    )


def build_rate_snapshot(rate_card: FreightRateCard) -> dict[str, Any]:
    return {
        "carrier": rate_card.carrier,
        "origin": rate_card.origin,
        "destination": rate_card.destination,
        "transport_mode": rate_card.transport_mode,
        "currency": rate_card.currency,
        "freight_cost": str(rate_card.freight_cost),
        "origin_thc_cost": str(rate_card.origin_thc_cost),
        "destination_thc_cost": str(rate_card.destination_thc_cost),
        "cha_fee_cost": str(rate_card.cha_fee_cost),
        "transport_cost": str(rate_card.transport_cost),
        "transit_days": rate_card.transit_days,
        "valid_from": rate_card.valid_from.isoformat(),
        "valid_until": (
            rate_card.valid_until.isoformat()
            if rate_card.valid_until
            else None
        ),
    }


def make_quote_number() -> str:
    return f"ORZ-{current_date():%Y%m%d}-{token_hex(3).upper()}"


def quote_expiration(valid_for_days: int) -> date:
    return current_date() + timedelta(days=valid_for_days)


def _safe_paragraph_text(value: str | None) -> str:
    return escape(value or "").replace("\n", "<br/>")


def _currency_amount(currency: str, amount: Decimal | str | float) -> str:
    return f"{currency} {Decimal(str(amount)):,.2f}"


def _draw_page(canvas, document) -> None:
    canvas.saveState()
    width, height = A4
    canvas.setFillColor(colors.HexColor("#12233f"))
    canvas.rect(0, height - 23 * mm, width, 23 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 17)
    canvas.drawString(18 * mm, height - 14 * mm, "ORYZEN")
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(
        width - 18 * mm,
        height - 14 * mm,
        "FREIGHT QUOTATION",
    )
    canvas.setStrokeColor(colors.HexColor("#dce3ed"))
    canvas.line(18 * mm, 15 * mm, width - 18 * mm, 15 * mm)
    canvas.setFillColor(colors.HexColor("#64748b"))
    canvas.setFont("Helvetica", 8)
    canvas.drawString(18 * mm, 10 * mm, "Prepared by Oryzen Freight")
    canvas.drawRightString(
        width - 18 * mm,
        10 * mm,
        f"Page {document.page}",
    )
    canvas.restoreState()


def render_quote_pdf(quote: FreightQuote) -> bytes:
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=31 * mm,
        bottomMargin=23 * mm,
        title=f"Freight quotation {quote.quote_number}",
        author="Oryzen",
    )
    base = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "QuoteTitle",
        parent=base["Title"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=25,
        textColor=colors.HexColor("#12233f"),
        alignment=TA_LEFT,
        spaceAfter=2 * mm,
    )
    muted_style = ParagraphStyle(
        "QuoteMuted",
        parent=base["Normal"],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#64748b"),
    )
    label_style = ParagraphStyle(
        "QuoteLabel",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#64748b"),
    )
    value_style = ParagraphStyle(
        "QuoteValue",
        parent=base["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#12233f"),
    )
    right_style = ParagraphStyle(
        "QuoteRight",
        parent=value_style,
        alignment=TA_RIGHT,
    )

    story = [
        Paragraph("Freight quotation", title_style),
        Paragraph(
            f"Quote {escape(quote.quote_number)} &nbsp;·&nbsp; "
            f"Issued {quote.created_at:%d %b %Y}",
            muted_style,
        ),
        Spacer(1, 8 * mm),
    ]

    customer_content = (
        f"<b>{_safe_paragraph_text(quote.customer_name)}</b>"
        + (
            f"<br/>{_safe_paragraph_text(quote.customer_address)}"
            if quote.customer_address
            else ""
        )
        + (
            f"<br/>{_safe_paragraph_text(quote.customer_email)}"
            if quote.customer_email
            else ""
        )
    )
    lane_content = (
        f"<b>{_safe_paragraph_text(quote.origin)}</b>"
        f"<br/>to<br/><b>{_safe_paragraph_text(quote.destination)}</b>"
    )
    details = Table(
        [
            [
                Paragraph("PREPARED FOR", label_style),
                Paragraph("SHIPMENT LANE", label_style),
                Paragraph("VALID UNTIL", label_style),
            ],
            [
                Paragraph(customer_content, value_style),
                Paragraph(lane_content, value_style),
                Paragraph(quote.valid_until.strftime("%d %b %Y"), value_style),
            ],
        ],
        colWidths=[60 * mm, 72 * mm, 42 * mm],
    )
    details.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f4f7fb")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#e2e8f0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4 * mm),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4 * mm),
                ("TOPPADDING", (0, 0), (-1, 0), 3 * mm),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 1 * mm),
                ("TOPPADDING", (0, 1), (-1, 1), 1 * mm),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 4 * mm),
            ]
        )
    )
    story.extend(
        [
            details,
            Spacer(1, 7 * mm),
            Paragraph(
                f"<b>{escape(quote.carrier)}</b> &nbsp;·&nbsp; "
                f"{escape(quote.transport_mode)}"
                + (
                    f" &nbsp;·&nbsp; {quote.transit_days} transit days"
                    if quote.transit_days is not None
                    else ""
                ),
                value_style,
            ),
            Spacer(1, 5 * mm),
        ]
    )

    table_data = [
        [
            Paragraph("<b>SERVICE</b>", label_style),
            Paragraph("<b>AMOUNT</b>", right_style),
        ]
    ]
    for item in quote.line_items:
        table_data.append(
            [
                Paragraph(
                    _safe_paragraph_text(item["description"]),
                    value_style,
                ),
                Paragraph(
                    _currency_amount(quote.currency, item["sell_amount"]),
                    right_style,
                ),
            ]
        )
    table_data.append(
        [
            Paragraph("<b>Total quoted amount</b>", value_style),
            Paragraph(
                f"<b>{_currency_amount(quote.currency, quote.total_sell)}</b>",
                right_style,
            ),
        ]
    )
    charges = Table(
        table_data,
        colWidths=[118 * mm, 56 * mm],
        repeatRows=1,
        hAlign="LEFT",
    )
    charges.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef2f7")),
                ("LINEBELOW", (0, 0), (-1, 0), 0.7, colors.HexColor("#cbd5e1")),
                ("LINEBELOW", (0, 1), (-1, -2), 0.35, colors.HexColor("#e2e8f0")),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#f4f7fb")),
                ("LINEABOVE", (0, -1), (-1, -1), 0.8, colors.HexColor("#12233f")),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4 * mm),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4 * mm),
                ("TOPPADDING", (0, 0), (-1, -1), 3 * mm),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3 * mm),
            ]
        )
    )
    story.extend(
        [
            charges,
            Spacer(1, 8 * mm),
            Paragraph("Quotation terms", label_style),
            Spacer(1, 1 * mm),
            Paragraph(
                "This quotation is valid through the date above and is subject "
                "to carrier space and final operational confirmation. Customs "
                "duties, taxes, and charges not listed above are excluded. "
                + _safe_paragraph_text(quote.notes),
                muted_style,
            ),
        ]
    )
    document.build(story, onFirstPage=_draw_page, onLaterPages=_draw_page)
    return buffer.getvalue()
