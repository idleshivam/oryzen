"""add message queue and exception holds

Revision ID: c91f8e2a604b
Revises: b74f1a8c0d29
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c91f8e2a604b"
down_revision: Union[str, Sequence[str], None] = "b74f1a8c0d29"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("shipments") as batch_op:
        batch_op.add_column(
            sa.Column("exception_previous_status", sa.String(length=50), nullable=True)
        )

    op.create_table(
        "message_queue",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("shipment_id", sa.Integer(), nullable=False),
        sa.Column("timeline_event_id", sa.Integer(), nullable=False),
        sa.Column("channel", sa.String(length=20), nullable=False),
        sa.Column("recipient", sa.String(length=255), nullable=False),
        sa.Column("subject", sa.String(length=255), nullable=True),
        sa.Column("body_text", sa.Text(), nullable=False),
        sa.Column("body_html", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("max_attempts", sa.Integer(), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(), nullable=False),
        sa.Column("provider_message_id", sa.String(length=100), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("sent_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["shipment_id"],
            ["shipments.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["timeline_event_id"],
            ["timeline_events.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "timeline_event_id",
            "channel",
            "recipient",
            name="uq_message_queue_event_channel_recipient",
        ),
    )
    op.create_index(
        "ix_message_queue_organization_id",
        "message_queue",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        "ix_message_queue_shipment_id",
        "message_queue",
        ["shipment_id"],
        unique=False,
    )
    op.create_index(
        "ix_message_queue_timeline_event_id",
        "message_queue",
        ["timeline_event_id"],
        unique=False,
    )
    op.create_index(
        "ix_message_queue_delivery_due",
        "message_queue",
        ["status", "next_attempt_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_message_queue_delivery_due", table_name="message_queue")
    op.drop_index("ix_message_queue_timeline_event_id", table_name="message_queue")
    op.drop_index("ix_message_queue_shipment_id", table_name="message_queue")
    op.drop_index("ix_message_queue_organization_id", table_name="message_queue")
    op.drop_table("message_queue")
    with op.batch_alter_table("shipments") as batch_op:
        batch_op.drop_column("exception_previous_status")
