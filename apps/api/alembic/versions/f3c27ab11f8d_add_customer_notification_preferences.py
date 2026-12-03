"""add customer notification preferences and worker delivery state

Revision ID: f3c27ab11f8d
Revises: c91f8e2a604b
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f3c27ab11f8d"
down_revision: Union[str, Sequence[str], None] = "c91f8e2a604b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_customers_organization_id_id",
        "customers",
        ["organization_id", "id"],
    )
    op.create_table(
        "customer_notification_preferences",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("channel", sa.String(length=20), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("consent_status", sa.String(length=20), nullable=False),
        sa.Column("consented_at", sa.DateTime(), nullable=True),
        sa.Column("consent_recipient", sa.String(length=255), nullable=True),
        sa.Column("consent_source", sa.String(length=100), nullable=True),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "channel IN ('email', 'sms', 'whatsapp')",
            name="ck_customer_notification_preference_channel",
        ),
        sa.CheckConstraint(
            "consent_status IN ('not_provided', 'active', 'revoked')",
            name="ck_customer_notification_preference_consent_status",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            ondelete="CASCADE",
            name="fk_customer_notification_preferences_organization",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["customers.organization_id", "customers.id"],
            ondelete="CASCADE",
            name="fk_customer_notification_preferences_customer_org",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organization_id",
            "customer_id",
            "channel",
            name="uq_customer_notification_preference_channel",
        ),
    )
    op.create_index(
        "ix_customer_notification_preferences_org_customer",
        "customer_notification_preferences",
        ["organization_id", "customer_id"],
        unique=False,
    )

    with op.batch_alter_table("message_queue") as batch_op:
        batch_op.add_column(
            sa.Column(
                "recipient_type",
                sa.String(length=20),
                server_default=sa.text("'customer'"),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column("recipient_customer_id", sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("recipient_employee_id", sa.Integer(), nullable=True)
        )
        batch_op.add_column(sa.Column("suppressed_at", sa.DateTime(), nullable=True))
        batch_op.create_foreign_key(
            "fk_message_queue_recipient_customer",
            "customers",
            ["recipient_customer_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            "fk_message_queue_recipient_employee",
            "employees",
            ["recipient_employee_id"],
            ["id"],
            ondelete="SET NULL",
        )

    op.create_index(
        "ix_message_queue_recipient_customer",
        "message_queue",
        ["organization_id", "recipient_customer_id", "channel"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_message_queue_recipient_customer",
        table_name="message_queue",
    )
    with op.batch_alter_table("message_queue") as batch_op:
        batch_op.drop_constraint(
            "fk_message_queue_recipient_employee",
            type_="foreignkey",
        )
        batch_op.drop_constraint(
            "fk_message_queue_recipient_customer",
            type_="foreignkey",
        )
        batch_op.drop_column("suppressed_at")
        batch_op.drop_column("recipient_employee_id")
        batch_op.drop_column("recipient_customer_id")
        batch_op.drop_column("recipient_type")

    op.drop_index(
        "ix_customer_notification_preferences_org_customer",
        table_name="customer_notification_preferences",
    )
    op.drop_table("customer_notification_preferences")
    op.drop_constraint(
        "uq_customers_organization_id_id",
        "customers",
        type_="unique",
    )
