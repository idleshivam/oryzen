"""allow customs documents to be ingested before port details are known

Revision ID: c73d2fe986a1
Revises: 8c149d63ab21
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c73d2fe986a1"
down_revision: Union[str, Sequence[str], None] = "9d25e871bc42"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "customs_clearances",
        "port_code",
        existing_type=sa.String(length=20),
        nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        "customs_clearances",
        "port_code",
        existing_type=sa.String(length=20),
        nullable=False,
    )
