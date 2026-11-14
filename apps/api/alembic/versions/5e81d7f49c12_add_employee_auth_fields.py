"""add employee auth fields

Revision ID: 5e81d7f49c12
Revises: 434829224e58
Create Date: 2026-11-14
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "5e81d7f49c12"
down_revision: Union[str, Sequence[str], None] = "434829224e58"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add hashed_password column to employees
    op.add_column(
        "employees",
        sa.Column("hashed_password", sa.String(length=255), nullable=True),
    )

    # 2. Add unique index to email
    op.create_index(
        "ix_employees_email",
        "employees",
        ["email"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_employees_email", table_name="employees")
    op.drop_column("employees", "hashed_password")

