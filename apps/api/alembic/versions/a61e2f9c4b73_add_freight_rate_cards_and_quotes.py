"""add freight rate cards and quotations

Revision ID: a61e2f9c4b73
Revises: d8a4c31f6b92
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a61e2f9c4b73"
down_revision: Union[str, Sequence[str], None] = "d8a4c31f6b92"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "freight_rate_cards",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("origin", sa.String(length=255), nullable=False),
        sa.Column("destination", sa.String(length=255), nullable=False),
        sa.Column("transport_mode", sa.String(length=30), nullable=False),
        sa.Column("carrier", sa.String(length=255), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("freight_cost", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column(
            "origin_thc_cost",
            sa.Numeric(precision=12, scale=2),
            nullable=False,
        ),
        sa.Column(
            "destination_thc_cost",
            sa.Numeric(precision=12, scale=2),
            nullable=False,
        ),
        sa.Column("cha_fee_cost", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("transport_cost", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("margin_percent", sa.Numeric(precision=6, scale=2), nullable=False),
        sa.Column("transit_days", sa.Integer(), nullable=True),
        sa.Column("valid_from", sa.Date(), nullable=False),
        sa.Column("valid_until", sa.Date(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_freight_rate_cards_organization_id",
        "freight_rate_cards",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        "ix_freight_rate_cards_lane_mode_currency",
        "freight_rate_cards",
        [
            "organization_id",
            "origin",
            "destination",
            "transport_mode",
            "currency",
        ],
        unique=False,
    )

    op.create_table(
        "freight_quotes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("rate_card_id", sa.Integer(), nullable=True),
        sa.Column("created_by_employee_id", sa.Integer(), nullable=True),
        sa.Column("quote_number", sa.String(length=32), nullable=False),
        sa.Column("customer_name", sa.String(length=255), nullable=False),
        sa.Column("customer_address", sa.Text(), nullable=True),
        sa.Column("customer_email", sa.String(length=255), nullable=True),
        sa.Column("origin", sa.String(length=255), nullable=False),
        sa.Column("destination", sa.String(length=255), nullable=False),
        sa.Column("transport_mode", sa.String(length=30), nullable=False),
        sa.Column("carrier", sa.String(length=255), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("transit_days", sa.Integer(), nullable=True),
        sa.Column("margin_percent", sa.Numeric(precision=6, scale=2), nullable=False),
        sa.Column("total_cost", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("total_sell", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("rate_snapshot", sa.JSON(), nullable=False),
        sa.Column("line_items", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("valid_until", sa.Date(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["created_by_employee_id"],
            ["employees.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["customer_id"],
            ["customers.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["rate_card_id"],
            ["freight_rate_cards.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_freight_quotes_organization_id",
        "freight_quotes",
        ["organization_id"],
        unique=False,
    )
    op.create_index(
        "ix_freight_quotes_customer_id",
        "freight_quotes",
        ["customer_id"],
        unique=False,
    )
    op.create_index(
        "ix_freight_quotes_rate_card_id",
        "freight_quotes",
        ["rate_card_id"],
        unique=False,
    )
    op.create_index(
        "ix_freight_quotes_quote_number",
        "freight_quotes",
        ["quote_number"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_freight_quotes_quote_number", table_name="freight_quotes")
    op.drop_index("ix_freight_quotes_rate_card_id", table_name="freight_quotes")
    op.drop_index("ix_freight_quotes_customer_id", table_name="freight_quotes")
    op.drop_index(
        "ix_freight_quotes_organization_id",
        table_name="freight_quotes",
    )
    op.drop_table("freight_quotes")
    op.drop_index(
        "ix_freight_rate_cards_lane_mode_currency",
        table_name="freight_rate_cards",
    )
    op.drop_index(
        "ix_freight_rate_cards_organization_id",
        table_name="freight_rate_cards",
    )
    op.drop_table("freight_rate_cards")
