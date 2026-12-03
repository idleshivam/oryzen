"""add idempotent carrier tracking webhook events

Revision ID: b7d3e1a4c902
Revises: a91d2e7c4f06
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b7d3e1a4c902"
down_revision: Union[str, Sequence[str], None] = "a91d2e7c4f06"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "timeline_events",
        sa.Column("actor", sa.String(length=100), nullable=True),
    )
    op.create_table(
        "tracking_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(length=100), nullable=False),
        sa.Column("external_event_id", sa.String(length=255), nullable=True),
        sa.Column("event_key", sa.String(length=64), nullable=False),
        sa.Column("shipment_id", sa.Integer(), nullable=False),
        sa.Column("container_id", sa.Integer(), nullable=True),
        sa.Column("event_code", sa.String(length=100), nullable=True),
        sa.Column("event_name", sa.String(length=255), nullable=False),
        sa.Column("normalized_event", sa.String(length=50), nullable=False),
        sa.Column("occurred_at", sa.DateTime(), nullable=False),
        sa.Column("location", sa.String(length=255), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("resulting_status", sa.String(length=50), nullable=False),
        sa.Column("received_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["shipment_id"],
            ["shipments.id"],
            name="fk_tracking_events_shipment_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["container_id"],
            ["shipment_containers.id"],
            name="fk_tracking_events_container_id",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_key", name="uq_tracking_events_event_key"),
    )
    op.create_index(
        "ix_tracking_events_shipment_id",
        "tracking_events",
        ["shipment_id"],
        unique=False,
    )
    op.create_index(
        "ix_tracking_events_container_id",
        "tracking_events",
        ["container_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_tracking_events_container_id",
        table_name="tracking_events",
    )
    op.drop_index(
        "ix_tracking_events_shipment_id",
        table_name="tracking_events",
    )
    op.drop_table("tracking_events")
    op.drop_column("timeline_events", "actor")
