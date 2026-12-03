from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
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

