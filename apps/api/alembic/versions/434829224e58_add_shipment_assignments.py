"""add shipment assignments

Revision ID: 434829224e58
Revises: 2da46f03122f
Create Date: 2026-09-01
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "434829224e58"
down_revision: Union[str, Sequence[str], None] = "2da46f03122f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ---------------------------------------------------------
    # Create shipment assignments
    # ---------------------------------------------------------
    op.create_table(
        "shipment_assignments",
        sa.Column("id", sa.Integer(), nullable=False),

        sa.Column(
            "shipment_id",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "employee_id",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "assigned_by",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "status",
            sa.String(length=50),
            nullable=False,
        ),

        sa.Column(
            "assigned_at",
            sa.DateTime(),
            nullable=False,
        ),

        sa.ForeignKeyConstraint(
            ["shipment_id"],
            ["shipments.id"],
            name="fk_shipment_assignments_shipment_id_shipments",
        ),

        sa.ForeignKeyConstraint(
            ["employee_id"],
            ["employees.id"],
            name="fk_shipment_assignments_employee_id_employees",
        ),

        sa.ForeignKeyConstraint(
            ["assigned_by"],
            ["employees.id"],
            name="fk_shipment_assignments_assigned_by_employees",
        ),

        sa.PrimaryKeyConstraint("id"),

        sa.UniqueConstraint(
            "shipment_id",
            "employee_id",
            name="uq_shipment_employee_assignment",
        ),
    )

    # ---------------------------------------------------------
    # Indexes
    # ---------------------------------------------------------
    op.create_index(
        "ix_shipment_assignments_shipment_id",
        "shipment_assignments",
        ["shipment_id"],
        unique=False,
    )

    op.create_index(
        "ix_shipment_assignments_employee_id",
        "shipment_assignments",
        ["employee_id"],
        unique=False,
    )

    op.create_index(
        "ix_shipment_assignments_assigned_by",
        "shipment_assignments",
        ["assigned_by"],
        unique=False,
    )


def downgrade() -> None:
    # ---------------------------------------------------------
    # Remove indexes
    # ---------------------------------------------------------
    op.drop_index(
        "ix_shipment_assignments_assigned_by",
        table_name="shipment_assignments",
    )

    op.drop_index(
        "ix_shipment_assignments_employee_id",
        table_name="shipment_assignments",
    )

    op.drop_index(
        "ix_shipment_assignments_shipment_id",
        table_name="shipment_assignments",
    )

    # ---------------------------------------------------------
    # Remove foreign keys
    # ---------------------------------------------------------
    op.drop_constraint(
        "fk_shipment_assignments_assigned_by_employees",
        "shipment_assignments",
        type_="foreignkey",
    )

    op.drop_constraint(
        "fk_shipment_assignments_employee_id_employees",
        "shipment_assignments",
        type_="foreignkey",
    )

    op.drop_constraint(
        "fk_shipment_assignments_shipment_id_shipments",
        "shipment_assignments",
        type_="foreignkey",
    )

    # ---------------------------------------------------------
    # Remove table
    # ---------------------------------------------------------
    op.drop_table("shipment_assignments")
