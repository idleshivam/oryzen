from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class CustomerNotificationPreference(Base):
    __tablename__ = "customer_notification_preferences"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            ondelete="CASCADE",
            name="fk_customer_notification_preferences_organization",
        ),
        ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["customers.organization_id", "customers.id"],
            ondelete="CASCADE",
            name="fk_customer_notification_preferences_customer_org",
        ),
        UniqueConstraint(
            "organization_id",
            "customer_id",
            "channel",
            name="uq_customer_notification_preference_channel",
        ),
        CheckConstraint(
            "channel IN ('email', 'sms', 'whatsapp')",
            name="ck_customer_notification_preference_channel",
        ),
        CheckConstraint(
            "consent_status IN ('not_provided', 'active', 'revoked')",
            name="ck_customer_notification_preference_consent_status",
        ),
        Index(
            "ix_customer_notification_preferences_org_customer",
            "organization_id",
            "customer_id",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(nullable=False)
    customer_id: Mapped[int] = mapped_column(nullable=False)
    channel: Mapped[str] = mapped_column(String(20), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    consent_status: Mapped[str] = mapped_column(
        String(20),
        default="not_provided",
        nullable=False,
    )
    consented_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )
    consent_recipient: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    consent_source: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )
