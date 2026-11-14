"""add customs documents and timeline

Revision ID: 6f92e8a51b23
Revises: 5e81d7f49c12
Create Date: 2026-11-14
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "6f92e8a51b23"
down_revision: Union[str, Sequence[str], None] = "5e81d7f49c12"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. customs_clearances
    op.create_table(
        "customs_clearances",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("shipment_id", sa.Integer(), nullable=False),
        sa.Column("filing_type", sa.String(length=20), nullable=False),
        sa.Column("document_number", sa.String(length=100), nullable=True),
        sa.Column("filing_date", sa.DateTime(), nullable=True),
        sa.Column("port_code", sa.String(length=20), nullable=False),
        sa.Column("customs_house", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("assessable_value", sa.Float(), nullable=True),
        sa.Column("duty_amount", sa.Float(), nullable=True),
        sa.Column("duty_paid_at", sa.DateTime(), nullable=True),
        sa.Column("out_of_charge_at", sa.DateTime(), nullable=True),
        sa.Column("remarks", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["shipment_id"],
            ["shipments.id"],
            name="fk_customs_clearances_shipment_id_shipments",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_customs_clearances_shipment_id",
        "customs_clearances",
        ["shipment_id"],
        unique=True,
    )
    op.create_index(
        "ix_customs_clearances_document_number",
        "customs_clearances",
        ["document_number"],
        unique=False,
    )

    # 2. shipment_documents
    op.create_table(
        "shipment_documents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("shipment_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("doc_type", sa.String(length=50), nullable=False),
        sa.Column("file_url", sa.String(length=1000), nullable=False),
        sa.Column("file_size", sa.String(length=50), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("uploaded_by", sa.String(length=255), nullable=True),
        sa.Column("uploaded_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["shipment_id"],
            ["shipments.id"],
            name="fk_shipment_documents_shipment_id_shipments",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_shipment_documents_shipment_id",
        "shipment_documents",
        ["shipment_id"],
        unique=False,
    )

    # 3. timeline_events
    op.create_table(
        "timeline_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("shipment_id", sa.Integer(), nullable=False),
        sa.Column("stage", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("location", sa.String(length=255), nullable=True),
        sa.Column("occurred_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["shipment_id"],
            ["shipments.id"],
            name="fk_timeline_events_shipment_id_shipments",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_timeline_events_shipment_id",
        "timeline_events",
        ["shipment_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("timeline_events")
    op.drop_table("shipment_documents")
    op.drop_table("customs_clearances")

