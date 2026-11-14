"""Add organizations and employees

Revision ID: 073c84761504
Revises: b61221b6a0a9
Create Date: 2026-08-25
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "073c84761504"
down_revision: Union[str, Sequence[str], None] = "b61221b6a0a9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ---------------------------------------------------------
    # 1. Create organizations
    # ---------------------------------------------------------
    op.create_table(
        "organizations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("code", sa.String(length=100), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_organizations_code",
        "organizations",
        ["code"],
        unique=True,
    )

    # ---------------------------------------------------------
    # 2. Create employees
    # ---------------------------------------------------------
    op.create_table(
        "employees",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("department", sa.String(length=100), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_employees_organization_id_organizations",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_employees_organization_id",
        "employees",
        ["organization_id"],
        unique=False,
    )

    # ---------------------------------------------------------
    # 3. Create initial organization for existing data
    # ---------------------------------------------------------
    op.execute(
        """
        INSERT INTO organizations (name, code, created_at)
        VALUES (
            'ABC Logistics',
            'ABC-LOGISTICS',
            NOW()
        )
        """
    )

    # ---------------------------------------------------------
    # 4. Add organization_id to customers as nullable
    # ---------------------------------------------------------
    op.add_column(
        "customers",
        sa.Column(
            "organization_id",
            sa.Integer(),
            nullable=True,
        ),
    )

    op.create_index(
        "ix_customers_organization_id",
        "customers",
        ["organization_id"],
        unique=False,
    )

    # ---------------------------------------------------------
    # 5. Assign existing customers to ABC Logistics
    # ---------------------------------------------------------
    op.execute(
        """
        UPDATE customers
        SET organization_id = organizations.id
        FROM organizations
        WHERE organizations.code = 'ABC-LOGISTICS'
        """
    )

    # ---------------------------------------------------------
    # 6. Add foreign key to customers
    # ---------------------------------------------------------
    op.create_foreign_key(
        "fk_customers_organization_id_organizations",
        "customers",
        "organizations",
        ["organization_id"],
        ["id"],
    )

    # ---------------------------------------------------------
    # 7. Make customer organization_id required
    # ---------------------------------------------------------
    op.alter_column(
        "customers",
        "organization_id",
        existing_type=sa.Integer(),
        nullable=False,
    )

    # ---------------------------------------------------------
    # 8. Add organization_id to jobs as nullable
    # ---------------------------------------------------------
    op.add_column(
        "jobs",
        sa.Column(
            "organization_id",
            sa.Integer(),
            nullable=True,
        ),
    )

    op.create_index(
        "ix_jobs_organization_id",
        "jobs",
        ["organization_id"],
        unique=False,
    )

    # ---------------------------------------------------------
    # 9. Assign existing jobs to their customer's organization
    # ---------------------------------------------------------
    op.execute(
        """
        UPDATE jobs
        SET organization_id = customers.organization_id
        FROM customers
        WHERE jobs.customer_id = customers.id
        """
    )

    # ---------------------------------------------------------
    # 10. Add foreign key to jobs
    # ---------------------------------------------------------
    op.create_foreign_key(
        "fk_jobs_organization_id_organizations",
        "jobs",
        "organizations",
        ["organization_id"],
        ["id"],
    )

    # ---------------------------------------------------------
    # 11. Make job organization_id required
    # ---------------------------------------------------------
    op.alter_column(
        "jobs",
        "organization_id",
        existing_type=sa.Integer(),
        nullable=False,
    )


def downgrade() -> None:
    # Jobs
    op.drop_constraint(
        "fk_jobs_organization_id_organizations",
        "jobs",
        type_="foreignkey",
    )

    op.drop_index(
        "ix_jobs_organization_id",
        table_name="jobs",
    )

    op.drop_column(
        "jobs",
        "organization_id",
    )

    # Customers
    op.drop_constraint(
        "fk_customers_organization_id_organizations",
        "customers",
        type_="foreignkey",
    )

    op.drop_index(
        "ix_customers_organization_id",
        table_name="customers",
    )

    op.drop_column(
        "customers",
        "organization_id",
    )

    # Employees
    op.drop_index(
        "ix_employees_organization_id",
        table_name="employees",
    )

    op.drop_table("employees")

    # Organizations
    op.drop_index(
        "ix_organizations_code",
        table_name="organizations",
    )

    op.drop_table("organizations")

