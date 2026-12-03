from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Shipment(Base):
    __tablename__ = "shipments"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id"),
        nullable=False,
        index=True
    )

    parent_shipment_id: Mapped[int | None] = mapped_column(
        ForeignKey("shipments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    reference_no: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default="Draft"
    )

    exception_previous_status: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    mode: Mapped[str] = mapped_column(
        String(50)
    )

    origin: Mapped[str] = mapped_column(
        String(255)
    )

    destination: Mapped[str] = mapped_column(
        String(255)
    )

    etd: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    eta: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    carrier: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    vessel: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    voyage_no: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    bl: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    container_count: Mapped[int] = mapped_column(
        default=0
    )

    container_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    weight: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    volume: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    commodity: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    incoterm: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )

    # ---------------------------------------------------------
    # Relationships
    # ---------------------------------------------------------

    job: Mapped["Job"] = relationship(
        back_populates="shipments"
    )

    parent_shipment: Mapped["Shipment | None"] = relationship(
        "Shipment",
        remote_side=[id],
        back_populates="sub_shipments",
        foreign_keys=[parent_shipment_id],
    )

    sub_shipments: Mapped[list["Shipment"]] = relationship(
        "Shipment",
        back_populates="parent_shipment",
        foreign_keys=[parent_shipment_id],
    )

    assignments: Mapped[list["ShipmentAssignment"]] = relationship(
        back_populates="shipment",
        cascade="all, delete-orphan"
    )

    customs_clearance: Mapped["CustomsClearance | None"] = relationship(
        "CustomsClearance",
        back_populates="shipment",
        uselist=False,
        cascade="all, delete-orphan",
    )

    documents: Mapped[list["ShipmentDocument"]] = relationship(
        "ShipmentDocument",
        back_populates="shipment",
        cascade="all, delete-orphan",
    )

    timeline_events: Mapped[list["TimelineEvent"]] = relationship(
        "TimelineEvent",
        back_populates="shipment",
        cascade="all, delete-orphan",
    )

    containers: Mapped[list["ShipmentContainer"]] = relationship(
        "ShipmentContainer",
        back_populates="shipment",
        cascade="all, delete-orphan",
    )

    invoices: Mapped[list["ShipmentInvoice"]] = relationship(
        "ShipmentInvoice",
        back_populates="shipment",
        cascade="all, delete-orphan",
    )

    charges: Mapped[list["ShipmentChargeItem"]] = relationship(
        "ShipmentChargeItem",
        back_populates="shipment",
        cascade="all, delete-orphan",
    )
