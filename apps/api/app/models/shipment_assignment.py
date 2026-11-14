from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ShipmentAssignment(Base):
    __tablename__ = "shipment_assignments"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    shipment_id: Mapped[int] = mapped_column(
        ForeignKey("shipments.id"),
        nullable=False,
        index=True
    )

    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id"),
        nullable=False,
        index=True
    )

    assigned_by: Mapped[int] = mapped_column(
        ForeignKey("employees.id"),
        nullable=False,
        index=True
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default="Active",
        nullable=False
    )

    assigned_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    shipment: Mapped["Shipment"] = relationship(
        back_populates="assignments"
    )

    employee: Mapped["Employee"] = relationship(
        foreign_keys=[employee_id]
    )

    assigner: Mapped["Employee"] = relationship(
        foreign_keys=[assigned_by]
    )

    __table_args__ = (
        UniqueConstraint(
            "shipment_id",
            "employee_id",
            name="uq_shipment_employee_assignment"
        ),
    )
