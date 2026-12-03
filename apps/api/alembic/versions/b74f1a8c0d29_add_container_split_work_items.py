"""add container split work items

Revision ID: b74f1a8c0d29
Revises: a61e2f9c4b73
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b74f1a8c0d29"
down_revision: Union[str, Sequence[str], None] = "a61e2f9c4b73"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("shipments") as batch_op:
        batch_op.add_column(
            sa.Column("parent_shipment_id", sa.Integer(), nullable=True),
        )
        batch_op.create_foreign_key(
            "fk_shipments_parent_shipment_id_shipments",
            "shipments",
            ["parent_shipment_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index(
            "ix_shipments_parent_shipment_id",
            ["parent_shipment_id"],
            unique=False,
        )
    op.create_table(
        "shipment_split_work_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("parent_shipment_id", sa.Integer(), nullable=False),
        sa.Column("child_shipment_id", sa.Integer(), nullable=False),
        sa.Column("container_id", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=30), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("requested_by_employee_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(
            ["child_shipment_id"],
            ["shipments.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["container_id"],
            ["shipment_containers.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["parent_shipment_id"],
            ["shipments.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["requested_by_employee_id"],
            ["employees.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_shipment_split_work_items_parent_shipment_id",
        "shipment_split_work_items",
        ["parent_shipment_id"],
        unique=False,
    )
    op.create_index(
        "ix_shipment_split_work_items_child_shipment_id",
        "shipment_split_work_items",
        ["child_shipment_id"],
        unique=True,
    )
    op.create_index(
        "ix_shipment_split_work_items_container_id",
        "shipment_split_work_items",
        ["container_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_shipment_split_work_items_container_id",
        table_name="shipment_split_work_items",
    )
    op.drop_index(
        "ix_shipment_split_work_items_child_shipment_id",
        table_name="shipment_split_work_items",
    )
    op.drop_index(
        "ix_shipment_split_work_items_parent_shipment_id",
        table_name="shipment_split_work_items",
    )
    op.drop_table("shipment_split_work_items")
    with op.batch_alter_table("shipments") as batch_op:
        batch_op.drop_index("ix_shipments_parent_shipment_id")
        batch_op.drop_constraint(
            "fk_shipments_parent_shipment_id_shipments",
            type_="foreignkey",
        )
        batch_op.drop_column("parent_shipment_id")
