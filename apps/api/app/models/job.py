from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.customer import Customer
from app.models.organization import Organization

if TYPE_CHECKING:
    from app.models.shipment import Shipment


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id"),
        nullable=False,
        index=True
    )

    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id"),
        nullable=False
    )

    origin: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    destination: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    transport_mode: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    cargo_profile: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(50),
        default="New",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    organization: Mapped["Organization"] = relationship(
        back_populates="jobs"
    )

    customer: Mapped["Customer"] = relationship()

    shipments: Mapped[list["Shipment"]] = relationship(
        "Shipment",
        back_populates="job",
        cascade="all, delete-orphan",
    )
