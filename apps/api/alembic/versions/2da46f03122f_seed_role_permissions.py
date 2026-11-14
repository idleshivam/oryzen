"""seed role permissions

Revision ID: 2da46f03122f
Revises: 79e42c2890bf
Create Date: 2026-09-01
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "2da46f03122f"
down_revision: Union[str, Sequence[str], None] = "79e42c2890bf"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ---------------------------------------------------------
    # Permission groups
    # ---------------------------------------------------------

    admin_permissions = [
        "shipment.view",
        "shipment.create",
        "shipment.update",
        "shipment.assign",
        "shipment.delete",

        "customer.view",
        "customer.create",
        "customer.update",

        "job.view",
        "job.create",
        "job.update",

        "employee.view",
        "employee.manage",

        "task.view",
        "task.create",
        "task.update",
        "task.assign",

        "document.view",
        "document.upload",
        "document.update",
        "document.delete",

        "finance.view",

        "customs.view",
        "customs.update",

        "organization.view",
        "organization.manage",

        "role.view",
        "role.manage",
    ]

    manager_permissions = [
        "shipment.view",
        "shipment.create",
        "shipment.update",
        "shipment.assign",

        "customer.view",
        "customer.create",
        "customer.update",

        "job.view",
        "job.create",
        "job.update",

        "employee.view",

        "task.view",
        "task.create",
        "task.update",
        "task.assign",

        "document.view",
        "document.upload",
        "document.update",

        "finance.view",

        "customs.view",

        "organization.view",

        "role.view",
    ]

    operations_permissions = [
        "shipment.view",
        "shipment.create",
        "shipment.update",

        "job.view",
        "job.create",
        "job.update",

        "task.view",
        "task.create",
        "task.update",
        "task.assign",

        "document.view",
    ]

    documentation_permissions = [
        "shipment.view",

        "job.view",

        "document.view",
        "document.upload",
        "document.update",
        "document.delete",
    ]

    customs_permissions = [
        "shipment.view",

        "job.view",

        "document.view",

        "customs.view",
        "customs.update",
    ]

    finance_permissions = [
        "shipment.view",

        "job.view",

        "customer.view",

        "document.view",

        "finance.view",
    ]

    role_permissions = {
        "Admin": admin_permissions,
        "Manager": manager_permissions,
        "Operations": operations_permissions,
        "Documentation": documentation_permissions,
        "Customs": customs_permissions,
        "Finance": finance_permissions,
    }

    # ---------------------------------------------------------
    # Build SQLAlchemy table representations
    # ---------------------------------------------------------

    roles = sa.table(
        "roles",
        sa.column("id", sa.Integer),
        sa.column("organization_id", sa.Integer),
        sa.column("name", sa.String),
    )

    permissions = sa.table(
        "permissions",
        sa.column("id", sa.Integer),
        sa.column("name", sa.String),
    )

    role_permissions_table = sa.table(
        "role_permissions",
        sa.column("role_id", sa.Integer),
        sa.column("permission_id", sa.Integer),
    )

    connection = op.get_bind()

    # ---------------------------------------------------------
    # Assign permissions to roles for every organization
    # ---------------------------------------------------------

    organization_ids = connection.execute(
        sa.text(
            """
            SELECT id
            FROM organizations
            """
        )
    ).fetchall()

    for organization_row in organization_ids:
        organization_id = organization_row[0]

        for role_name, permission_names in role_permissions.items():

            role_id = connection.execute(
                sa.select(roles.c.id)
                .where(
                    roles.c.organization_id == organization_id,
                    roles.c.name == role_name,
                )
            ).scalar_one_or_none()

            if role_id is None:
                continue

            for permission_name in permission_names:

                permission_id = connection.execute(
                    sa.select(permissions.c.id)
                    .where(
                        permissions.c.name == permission_name
                    )
                ).scalar_one_or_none()

                if permission_id is None:
                    continue

                existing = connection.execute(
                    sa.select(role_permissions_table.c.role_id)
                    .where(
                        role_permissions_table.c.role_id == role_id,
                        role_permissions_table.c.permission_id
                        == permission_id,
                    )
                ).first()

                if existing is None:
                    connection.execute(
                        role_permissions_table.insert().values(
                            role_id=role_id,
                            permission_id=permission_id,
                        )
                    )


def downgrade() -> None:
    # ---------------------------------------------------------
    # Remove the seeded role-permission assignments
    # ---------------------------------------------------------

    connection = op.get_bind()

    connection.execute(
        sa.text(
            """
            DELETE FROM role_permissions
            WHERE role_id IN (
                SELECT id
                FROM roles
                WHERE name IN (
                    'Admin',
                    'Manager',
                    'Operations',
                    'Documentation',
                    'Customs',
                    'Finance'
                )
            )
            """
        )
    )
