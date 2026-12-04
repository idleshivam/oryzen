"""allow multiple shipments per job

Revision ID: 9d25e871bc42
Revises: 8c149d63ab21
Create Date: 2026-11-14
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9d25e871bc42"
down_revision: Union[str, Sequence[str], None] = "8c149d63ab21"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    unique_constraints = inspector.get_unique_constraints("shipments")

    job_id_constraints = [
        constraint["name"]
        for constraint in unique_constraints
        if constraint.get("column_names") == ["job_id"]
        and constraint.get("name")
    ]

    with op.batch_alter_table("shipments") as batch_op:
        for constraint_name in job_id_constraints:
            batch_op.drop_constraint(
                constraint_name,
                type_="unique",
            )

        batch_op.create_index(
            "ix_shipments_job_id",
            ["job_id"],
            unique=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("shipments") as batch_op:
        batch_op.drop_index("ix_shipments_job_id")
        batch_op.create_unique_constraint("uq_shipments_job_id", ["job_id"])

