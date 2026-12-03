"""add containers and finance

Revision ID: 8c149d63ab21
Revises: 6f92e8a51b23
Create Date: 2026-11-14
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8c149d63ab21"
down_revision: Union[str, Sequence[str], None] = "6f92e8a51b23"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. shipment_containers
    op.create_table(
        "shipment_containers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("shipment_id", sa.Integer(), nullable=False),
        sa.Column("container_number", sa.String(length=50), nullable=False),
        sa.Column("seal_number", sa.String(length=50), nullable=True),
        sa.Column("container_type", sa.String(length=20), nullable=False),
        sa.Column("tare_weight", sa.Float(), nullable=True),
        sa.Column("payload_weight", sa.Float(), nullable=True),
        sa.Column("free_days", sa.Integer(), nullable=False),
        sa.Column("discharge_date", sa.DateTime(), nullable=True),
        sa.Column("last_free_date", sa.DateTime(), nullable=True),
        sa.Column("gated_out_date", sa.DateTime(), nullable=True),
        sa.Column("empty_return_date", sa.DateTime(), nullable=True),
        sa.Column("return_depot", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("daily_detention_rate", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["shipment_id"],
            ["shipments.id"],
            name="fk_shipment_containers_shipment_id_shipments",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_shipment_containers_shipment_id",
        "shipment_containers",
        ["shipment_id"],
        unique=False,
    )
    op.create_index(
        "ix_shipment_containers_container_number",
        "shipment_containers",
        ["container_number"],
        unique=False,
    )

    # 2. shipment_invoices
    op.create_table(
        "shipment_invoices",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("shipment_id", sa.Integer(), nullable=False),
        sa.Column("invoice_number", sa.String(length=100), nullable=False),
        sa.Column("currency", sa.String(length=10), nullable=False),
        sa.Column("total_amount", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("issued_date", sa.DateTime(), nullable=True),
        sa.Column("due_date", sa.DateTime(), nullable=True),
        sa.Column("paid_date", sa.DateTime(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["shipment_id"],
            ["shipments.id"],
            name="fk_shipment_invoices_shipment_id_shipments",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_shipment_invoices_shipment_id",
        "shipment_invoices",
        ["shipment_id"],
        unique=False,
    )
    op.create_index(
        "ix_shipment_invoices_invoice_number",
        "shipment_invoices",
        ["invoice_number"],
        unique=True,
    )

    # 3. shipment_charge_items
    op.create_table(
        "shipment_charge_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("shipment_id", sa.Integer(), nullable=False),
        sa.Column("invoice_id", sa.Integer(), nullable=True),
        sa.Column("category", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("currency", sa.String(length=10), nullable=False),
        sa.Column("buy_amount", sa.Float(), nullable=False),
        sa.Column("sell_amount", sa.Float(), nullable=False),
        sa.Column("is_disbursement", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["shipment_id"],
            ["shipments.id"],
            name="fk_shipment_charge_items_shipment_id_shipments",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["invoice_id"],
            ["shipment_invoices.id"],
            name="fk_shipment_charge_items_invoice_id_shipment_invoices",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_shipment_charge_items_shipment_id",
        "shipment_charge_items",
        ["shipment_id"],
        unique=False,
    )
    op.create_index(
        "ix_shipment_charge_items_invoice_id",
        "shipment_charge_items",
        ["invoice_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("shipment_charge_items")
    op.drop_table("shipment_invoices")
    op.drop_table("shipment_containers")

