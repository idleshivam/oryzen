from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ShipmentContainer(Base):
    __tablename__ = "shipment_containers"

    id: Mapped[int] = mapped_column(primary_key=True)

    shipment_id: Mapped[int] = mapped_column(
        ForeignKey("shipments.id"),
        nullable=False,
        index=True,
    )

    container_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )

    seal_number: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    container_type: Mapped[str] = mapped_column(
        String(20),
        default="40HC",  # "20GP", "40GP", "40HC", "40RH", "45HC", "20OT"
        nullable=False,
    )

    tare_weight: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    payload_weight: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    free_days: Mapped[int] = mapped_column(
        Integer,
        default=7,
        nullable=False,
    )

    discharge_date: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    last_free_date: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    demurrage_free_until: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    daily_demurrage_rate: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    detention_free_days: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    detention_free_until: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    gated_out_date: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    empty_return_date: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    return_depot: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default="Onboard Vessel",
        # "Onboard Vessel", "Discharged at Port", "Gated Out to CFS", "At Consignee Facility", "Returned Empty", "Detention Risk"
        nullable=False,
    )

    daily_detention_rate: Mapped[float] = mapped_column(
        Float,
        default=150.0,
        nullable=False,
    )

    rate_currency: Mapped[str] = mapped_column(
        String(10),
        default="USD",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    shipment: Mapped["Shipment"] = relationship(
        back_populates="containers"
    )

