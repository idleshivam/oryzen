"""add separate container clocks and taxable charge fields

Revision ID: e1108c32a4b7
Revises: c73d2fe986a1
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e1108c32a4b7"
down_revision: Union[str, Sequence[str], None] = "c73d2fe986a1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "shipment_containers",
        sa.Column("demurrage_free_until", sa.DateTime(), nullable=True),
    )
    op.add_column(
        "shipment_containers",
        sa.Column(
            "daily_demurrage_rate",
            sa.Float(),
            nullable=False,
            server_default="0",
        ),
    )
    op.add_column(
        "shipment_containers",
        sa.Column("detention_free_days", sa.Integer(), nullable=True),
    )
    op.add_column(
        "shipment_containers",
        sa.Column("detention_free_until", sa.DateTime(), nullable=True),
    )
    op.add_column(
        "shipment_containers",
        sa.Column(
            "rate_currency",
            sa.String(length=10),
            nullable=False,
            server_default="USD",
        ),
    )
    op.execute(
        "UPDATE shipment_containers "
        "SET demurrage_free_until = last_free_date "
        "WHERE demurrage_free_until IS NULL"
    )

    op.alter_column(
        "shipment_charge_items",
        "buy_amount",
        new_column_name="cost_amount",
        existing_type=sa.Float(),
        existing_nullable=False,
    )
    op.add_column(
        "shipment_charge_items",
        sa.Column("taxable", sa.Boolean(), nullable=True),
    )
    op.add_column(
        "shipment_charge_items",
        sa.Column(
            "tax_rate_percent",
            sa.Float(),
            nullable=False,
            server_default="0",
        ),
    )
    op.execute(
        "UPDATE shipment_charge_items SET taxable = NOT is_disbursement"
    )
    op.alter_column(
        "shipment_charge_items",
        "taxable",
        existing_type=sa.Boolean(),
        nullable=False,
    )
    op.alter_column(
        "shipment_containers",
        "daily_demurrage_rate",
        existing_type=sa.Float(),
        server_default=None,
    )
    op.alter_column(
        "shipment_charge_items",
        "tax_rate_percent",
        existing_type=sa.Float(),
        server_default=None,
    )
    op.alter_column(
        "shipment_containers",
        "rate_currency",
        existing_type=sa.String(length=10),
        server_default=None,
    )


def downgrade() -> None:
    op.alter_column(
        "shipment_charge_items",
        "cost_amount",
        new_column_name="buy_amount",
        existing_type=sa.Float(),
        existing_nullable=False,
    )
    op.drop_column("shipment_charge_items", "tax_rate_percent")
    op.drop_column("shipment_charge_items", "taxable")
    op.drop_column("shipment_containers", "detention_free_until")
    op.drop_column("shipment_containers", "detention_free_days")
    op.drop_column("shipment_containers", "rate_currency")
    op.drop_column("shipment_containers", "daily_demurrage_rate")
    op.drop_column("shipment_containers", "demurrage_free_until")
