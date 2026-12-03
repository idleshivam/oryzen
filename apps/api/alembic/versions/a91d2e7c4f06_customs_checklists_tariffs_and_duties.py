"""customs checklists, tariff rates, and duty calculations

Revision ID: a91d2e7c4f06
Revises: e1108c32a4b7
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a91d2e7c4f06"
down_revision: Union[str, Sequence[str], None] = "e1108c32a4b7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "customs_clearances",
        sa.Column(
            "tariff_country",
            sa.String(length=2),
            nullable=False,
            server_default="IN",
        ),
    )
    op.alter_column(
        "customs_clearances",
        "tariff_country",
        existing_type=sa.String(length=2),
        server_default=None,
    )

    op.create_table(
        "customs_tariff_rates",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("country_code", sa.String(length=2), nullable=False),
        sa.Column("hs_code", sa.String(length=12), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("bcd_rate_percent", sa.Numeric(precision=7, scale=4), nullable=False),
        sa.Column("gst_rate_percent", sa.Numeric(precision=7, scale=4), nullable=False),
        sa.Column("cess_rate_percent", sa.Numeric(precision=7, scale=4), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "country_code",
            "hs_code",
            name="uq_customs_tariff_country_hs_code",
        ),
    )
    op.create_index(
        "ix_customs_tariff_rates_country_code",
        "customs_tariff_rates",
        ["country_code"],
        unique=False,
    )
    op.create_index(
        "ix_customs_tariff_rates_hs_code",
        "customs_tariff_rates",
        ["hs_code"],
        unique=False,
    )

    op.create_table(
        "customs_duty_line_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("customs_clearance_id", sa.Integer(), nullable=False),
        sa.Column("tariff_rate_id", sa.Integer(), nullable=False),
        sa.Column("hs_code", sa.String(length=12), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("assessable_value", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("bcd_rate_percent", sa.Numeric(precision=7, scale=4), nullable=False),
        sa.Column("gst_rate_percent", sa.Numeric(precision=7, scale=4), nullable=False),
        sa.Column("cess_rate_percent", sa.Numeric(precision=7, scale=4), nullable=False),
        sa.Column("bcd_amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("gst_amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("cess_amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("total_duty", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.ForeignKeyConstraint(
            ["customs_clearance_id"],
            ["customs_clearances.id"],
            name="fk_customs_duty_lines_clearance",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["tariff_rate_id"],
            ["customs_tariff_rates.id"],
            name="fk_customs_duty_lines_tariff",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_customs_duty_line_items_customs_clearance_id",
        "customs_duty_line_items",
        ["customs_clearance_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_customs_duty_line_items_customs_clearance_id",
        table_name="customs_duty_line_items",
    )
    op.drop_table("customs_duty_line_items")
    op.drop_index(
        "ix_customs_tariff_rates_hs_code",
        table_name="customs_tariff_rates",
    )
    op.drop_index(
        "ix_customs_tariff_rates_country_code",
        table_name="customs_tariff_rates",
    )
    op.drop_table("customs_tariff_rates")
    op.drop_column("customs_clearances", "tariff_country")
