from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ShipmentDocument(Base):
    __tablename__ = "shipment_documents"

    id: Mapped[int] = mapped_column(primary_key=True)

    shipment_id: Mapped[int] = mapped_column(
        ForeignKey("shipments.id"),
        nullable=False,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    doc_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        # "Commercial Invoice", "Packing List", "Bill of Lading", "Bill of Entry", "Shipping Bill", "Certificate of Origin", "Arrival Notice", "Other"
    )

    file_url: Mapped[str] = mapped_column(
        String(1000),
        nullable=False,
    )

    file_size: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default="Pending",  # "Pending", "Received", "Approved", "Rejected"
        nullable=False,
    )

    uploaded_by: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    extracted_data: Mapped[dict[str, Any] | None] = mapped_column(
        JSON,
        nullable=True,
    )

    shipment: Mapped["Shipment"] = relationship(
        back_populates="documents"
    )

