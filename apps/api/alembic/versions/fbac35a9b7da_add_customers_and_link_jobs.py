"""Add customers and link jobs

Revision ID: fbac35a9b7da
Revises: 35cdc89aafc6
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "fbac35a9b7da"
down_revision: Union[str, Sequence[str], None] = "35cdc89aafc6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create customers table
    op.create_table(
        "customers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("code", sa.String(length=100), nullable=False),
        sa.Column("contact", sa.String(length=255), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=50), nullable=True),
        sa.Column("address", sa.String(length=500), nullable=True),
        sa.Column("account_manager", sa.String(length=255), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_customers_code",
        "customers",
        ["code"],
        unique=True,
    )

    # 2. Create the existing customer from the existing job data
    op.execute(
        """
        INSERT INTO customers (name, code)
        VALUES ('ABC Logistics', 'ABC-LOGISTICS')
        """
    )

    # 3. Add customer_id temporarily as nullable
    op.add_column(
        "jobs",
        sa.Column("customer_id", sa.Integer(), nullable=True),
    )

    # 4. Connect the existing job to ABC Logistics
    op.execute(
        """
        UPDATE jobs
        SET customer_id = customers.id
        FROM customers
        WHERE jobs.customer_name = customers.name
        """
    )

    # 5. Make customer_id required
    op.alter_column(
        "jobs",
        "customer_id",
        existing_type=sa.Integer(),
        nullable=False,
    )

    # 6. Add the foreign-key relationship
    op.create_foreign_key(
        "fk_jobs_customer_id_customers",
        "jobs",
        "customers",
        ["customer_id"],
        ["id"],
    )

    # 7. Remove the old duplicated customer_name column
    op.drop_column("jobs", "customer_name")


def downgrade() -> None:
    # Restore customer_name temporarily
    op.add_column(
        "jobs",
        sa.Column(
            "customer_name",
            sa.String(length=255),
            nullable=True,
        ),
    )

    # Restore customer names from customers
    op.execute(
        """
        UPDATE jobs
        SET customer_name = customers.name
        FROM customers
        WHERE jobs.customer_id = customers.id
        """
    )

    # Make customer_name required again
    op.alter_column(
        "jobs",
        "customer_name",
        existing_type=sa.String(length=255),
        nullable=False,
    )

    # Remove foreign key and customer_id
    op.drop_constraint(
        "fk_jobs_customer_id_customers",
        "jobs",
        type_="foreignkey",
    )

    op.drop_column("jobs", "customer_id")

    # Remove customers table
    op.drop_index("ix_customers_code", table_name="customers")
    op.drop_table("customers")