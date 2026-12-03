"""add AI document discrepancy reports

Revision ID: d8a4c31f6b92
Revises: c2f59a81d604
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d8a4c31f6b92"
down_revision: Union[str, Sequence[str], None] = "c2f59a81d604"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "shipment_documents",
        sa.Column("extracted_data", sa.JSON(), nullable=True),
    )
    op.create_table(
        "shipment_document_discrepancy_reports",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("shipment_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("missing_document_types", sa.JSON(), nullable=False),
        sa.Column("document_ids", sa.JSON(), nullable=False),
        sa.Column("findings", sa.JSON(), nullable=False),
        sa.Column("model_name", sa.String(length=100), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["shipment_id"],
            ["shipments.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_shipment_document_discrepancy_reports_shipment_id",
        "shipment_document_discrepancy_reports",
        ["shipment_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_shipment_document_discrepancy_reports_shipment_id",
        table_name="shipment_document_discrepancy_reports",
    )
    op.drop_table("shipment_document_discrepancy_reports")
    op.drop_column("shipment_documents", "extracted_data")
