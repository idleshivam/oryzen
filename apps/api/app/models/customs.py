from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class CustomsClearance(Base):
    __tablename__ = "customs_clearances"

    id: Mapped[int] = mapped_column(primary_key=True)

    shipment_id: Mapped[int] = mapped_column(
        ForeignKey("shipments.id"),
        nullable=False,
        unique=True,
        index=True,
    )

    filing_type: Mapped[str] = mapped_column(
        String(20),
        default="Import",  # "Import" (Bill of Entry) or "Export" (Shipping Bill)
        nullable=False,
    )

    tariff_country: Mapped[str] = mapped_column(
        String(2),
        default="IN",
        nullable=False,
    )

    document_number: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,  # BOE Number or Shipping Bill Number
    )

    filing_date: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    port_code: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,  # e.g., "INNSA1", "INBOM4", "USLAX"
    )

    customs_house: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default="Checklist Pending",
        # "Checklist Pending", "Checklist Approved", "Filed", "Assessment Complete", "Duty Paid", "Examination Ordered", "Out of Charge"
        nullable=False,
    )

    assessable_value: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    duty_amount: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    duty_paid_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    out_of_charge_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    remarks: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    shipment: Mapped["Shipment"] = relationship(
        back_populates="customs_clearance"
    )

    duty_line_items: Mapped[list["CustomsDutyLineItem"]] = relationship(
        back_populates="customs_clearance",
        cascade="all, delete-orphan",
    )


class CustomsTariffRate(Base):
    __tablename__ = "customs_tariff_rates"
    __table_args__ = (
        UniqueConstraint(
            "country_code",
            "hs_code",
            name="uq_customs_tariff_country_hs_code",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    country_code: Mapped[str] = mapped_column(String(2), nullable=False, index=True)
    hs_code: Mapped[str] = mapped_column(String(12), nullable=False, index=True)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    bcd_rate_percent: Mapped[Decimal] = mapped_column(Numeric(7, 4), nullable=False)
    gst_rate_percent: Mapped[Decimal] = mapped_column(Numeric(7, 4), nullable=False)
    cess_rate_percent: Mapped[Decimal] = mapped_column(Numeric(7, 4), nullable=False)


class CustomsDutyLineItem(Base):
    __tablename__ = "customs_duty_line_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    customs_clearance_id: Mapped[int] = mapped_column(
        ForeignKey("customs_clearances.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tariff_rate_id: Mapped[int] = mapped_column(
        ForeignKey("customs_tariff_rates.id", ondelete="RESTRICT"),
        nullable=False,
    )
    hs_code: Mapped[str] = mapped_column(String(12), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    assessable_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    bcd_rate_percent: Mapped[Decimal] = mapped_column(Numeric(7, 4), nullable=False)
    gst_rate_percent: Mapped[Decimal] = mapped_column(Numeric(7, 4), nullable=False)
    cess_rate_percent: Mapped[Decimal] = mapped_column(Numeric(7, 4), nullable=False)
    bcd_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    gst_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    cess_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    total_duty: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    customs_clearance: Mapped["CustomsClearance"] = relationship(
        back_populates="duty_line_items"
    )
