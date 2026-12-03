from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ShipmentInvoice(Base):
    __tablename__ = "shipment_invoices"

    id: Mapped[int] = mapped_column(primary_key=True)

    shipment_id: Mapped[int] = mapped_column(
        ForeignKey("shipments.id"),
        nullable=False,
        index=True,
    )

    invoice_number: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
        index=True,
    )

    currency: Mapped[str] = mapped_column(
        String(10),
        default="USD",
        nullable=False,
    )

    total_amount: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default="Draft",  # "Draft", "Issued", "Paid", "Overdue", "Cancelled"
        nullable=False,
    )

    issued_date: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    due_date: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    paid_date: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    shipment: Mapped["Shipment"] = relationship(
        back_populates="invoices"
    )

    charge_items: Mapped[list["ShipmentChargeItem"]] = relationship(
        back_populates="invoice"
    )


class ShipmentChargeItem(Base):
    __tablename__ = "shipment_charge_items"

    id: Mapped[int] = mapped_column(primary_key=True)

    shipment_id: Mapped[int] = mapped_column(
        ForeignKey("shipments.id"),
        nullable=False,
        index=True,
    )

    invoice_id: Mapped[int | None] = mapped_column(
        ForeignKey("shipment_invoices.id"),
        nullable=True,
        index=True,
    )

    category: Mapped[str] = mapped_column(
        String(100),
        # "Ocean/Air Freight", "Origin Terminal Charges", "Destination Port Dues", "Customs Clearance Fee", "Transportation", "Duties & Taxes (Disbursement)", "Detention & Demurrage"
        nullable=False,
    )

    description: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    currency: Mapped[str] = mapped_column(
        String(10),
        default="USD",
        nullable=False,
    )

    buy_amount: Mapped[float] = mapped_column(
        "cost_amount",
        Float,
        default=0.0,
        nullable=False,  # Cost / Payable
    )

    sell_amount: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,  # Revenue / Receivable
    )

    is_disbursement: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,  # Pass-through duty/port costs with 0 margin
    )

    taxable: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    tax_rate_percent: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    shipment: Mapped["Shipment"] = relationship(
        back_populates="charges"
    )

    invoice: Mapped["ShipmentInvoice | None"] = relationship(
        back_populates="charge_items"
    )

    @property
    def cost_amount(self) -> float:
        return self.buy_amount

    @cost_amount.setter
    def cost_amount(self, value: float) -> None:
        self.buy_amount = value

    @property
    def tax_amount(self) -> float:
        if not self.taxable or self.is_disbursement:
            return 0.0
        return round(self.sell_amount * self.tax_rate_percent / 100, 2)

