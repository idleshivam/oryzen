from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class TrackingEvent(Base):
    __tablename__ = "tracking_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    provider: Mapped[str] = mapped_column(String(100), nullable=False)
    external_event_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    event_key: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False,
    )
    shipment_id: Mapped[int] = mapped_column(
        ForeignKey("shipments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    container_id: Mapped[int | None] = mapped_column(
        ForeignKey("shipment_containers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    event_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    event_name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_event: Mapped[str] = mapped_column(String(50), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    resulting_status: Mapped[str] = mapped_column(String(50), nullable=False)
    received_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )
