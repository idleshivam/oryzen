"""add roles and employee roles

Revision ID: 43d13f8a6736
Revises: 073c84761504
Create Date: 2026-09-01
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "43d13f8a6736"
down_revision: Union[str, Sequence[str], None] = "073c84761504"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ---------------------------------------------------------
    # 1. Create roles table
    # ---------------------------------------------------------
    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "organization_id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "name",
            sa.String(length=100),
            nullable=False,
        ),
        sa.Column(
            "description",
            sa.String(length=500),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_roles_organization_id_organizations",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_roles_organization_id",
        "roles",
        ["organization_id"],
        unique=False,
    )

    # ---------------------------------------------------------
    # 2. Create default roles for every organization
    # ---------------------------------------------------------
    op.execute(
        """
        INSERT INTO roles (
            organization_id,
            name,
            description,
            created_at
        )
        SELECT
            id,
            'Admin',
            'Full access to the organization',
            NOW()
        FROM organizations
        """
    )

    op.execute(
        """
        INSERT INTO roles (
            organization_id,
            name,
            description,
            created_at
        )
        SELECT
            id,
            'Manager',
            'Manage employees, shipments, jobs, tasks and assignments',
            NOW()
        FROM organizations
        """
    )

    op.execute(
        """
        INSERT INTO roles (
            organization_id,
            name,
            description,
            created_at
        )
        SELECT
            id,
            'Operations',
            'Handle operational shipment activities',
            NOW()
        FROM organizations
        """
    )

    op.execute(
        """
        INSERT INTO roles (
            organization_id,
            name,
            description,
            created_at
        )
        SELECT
            id,
            'Documentation',
            'Handle shipment documentation',
            NOW()
        FROM organizations
        """
    )

    op.execute(
        """
        INSERT INTO roles (
            organization_id,
            name,
            description,
            created_at
        )
        SELECT
            id,
            'Customs',
            'Handle customs-related activities',
            NOW()
        FROM organizations
        """
    )

    op.execute(
        """
        INSERT INTO roles (
            organization_id,
            name,
            description,
            created_at
        )
        SELECT
            id,
            'Finance',
            'Handle finance-related activities',
            NOW()
        FROM organizations
        """
    )

    # ---------------------------------------------------------
    # 3. Add role_id to employees as nullable
    # ---------------------------------------------------------
    op.add_column(
        "employees",
        sa.Column(
            "role_id",
            sa.Integer(),
            nullable=True,
        ),
    )

    op.create_index(
        "ix_employees_role_id",
        "employees",
        ["role_id"],
        unique=False,
    )

    # ---------------------------------------------------------
    # 4. Assign existing employees to Manager role
    # ---------------------------------------------------------
    op.execute(
        """
        UPDATE employees
        SET role_id = roles.id
        FROM roles
        WHERE employees.organization_id = roles.organization_id
        AND roles.name = 'Manager'
        """
    )

    # ---------------------------------------------------------
    # 5. Add foreign key
    # ---------------------------------------------------------
    op.create_foreign_key(
        "fk_employees_role_id_roles",
        "employees",
        "roles",
        ["role_id"],
        ["id"],
    )

    # ---------------------------------------------------------
    # 6. Make role_id required
    # ---------------------------------------------------------
    op.alter_column(
        "employees",
        "role_id",
        existing_type=sa.Integer(),
        nullable=False,
    )


def downgrade() -> None:
    # ---------------------------------------------------------
    # Employees
    # ---------------------------------------------------------
    op.drop_constraint(
        "fk_employees_role_id_roles",
        "employees",
        type_="foreignkey",
    )

    op.drop_index(
        "ix_employees_role_id",
        table_name="employees",
    )

    op.drop_column(
        "employees",
        "role_id",
    )

    # ---------------------------------------------------------
    # Roles
    # ---------------------------------------------------------
    op.drop_index(
        "ix_roles_organization_id",
        table_name="roles",
    )

    op.drop_constraint(
        "fk_roles_organization_id_organizations",
        "roles",
        type_="foreignkey",
    )

    op.drop_table("roles")
