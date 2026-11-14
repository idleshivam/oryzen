"""add permissions

Revision ID: 79e42c2890bf
Revises: 43d13f8a6736
Create Date: 2026-09-01
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "79e42c2890bf"
down_revision: Union[str, Sequence[str], None] = "43d13f8a6736"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ---------------------------------------------------------
    # 1. Create global permissions
    # ---------------------------------------------------------
    op.create_table(
        "permissions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_permissions_name",
        "permissions",
        ["name"],
        unique=True,
    )

    # ---------------------------------------------------------
    # 2. Create role_permissions
    # ---------------------------------------------------------
    op.create_table(
        "role_permissions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("permission_id", sa.Integer(), nullable=False),

        sa.ForeignKeyConstraint(
            ["role_id"],
            ["roles.id"],
            name="fk_role_permissions_role_id_roles",
        ),

        sa.ForeignKeyConstraint(
            ["permission_id"],
            ["permissions.id"],
            name="fk_role_permissions_permission_id_permissions",
        ),

        sa.PrimaryKeyConstraint("id"),

        sa.UniqueConstraint(
            "role_id",
            "permission_id",
            name="uq_role_permission",
        ),
    )

    op.create_index(
        "ix_role_permissions_role_id",
        "role_permissions",
        ["role_id"],
        unique=False,
    )

    op.create_index(
        "ix_role_permissions_permission_id",
        "role_permissions",
        ["permission_id"],
        unique=False,
    )

    # ---------------------------------------------------------
    # 3. Create initial global permissions
    # ---------------------------------------------------------

    permissions = [
        (
            "shipment.view",
            "View shipments"
        ),
        (
            "shipment.create",
            "Create shipments"
        ),
        (
            "shipment.update",
            "Update shipment information"
        ),
        (
            "shipment.assign",
            "Assign shipments to employees"
        ),
        (
            "shipment.delete",
            "Delete shipments"
        ),

        (
            "customer.view",
            "View customers"
        ),
        (
            "customer.create",
            "Create customers"
        ),
        (
            "customer.update",
            "Update customer information"
        ),

        (
            "job.view",
            "View jobs"
        ),
        (
            "job.create",
            "Create jobs"
        ),
        (
            "job.update",
            "Update jobs"
        ),

        (
            "employee.view",
            "View employees"
        ),
        (
            "employee.manage",
            "Create, update and deactivate employees"
        ),

        (
            "task.view",
            "View tasks"
        ),
        (
            "task.create",
            "Create tasks"
        ),
        (
            "task.update",
            "Update tasks"
        ),
        (
            "task.assign",
            "Assign tasks to employees"
        ),

        (
            "document.view",
            "View shipment documents"
        ),
        (
            "document.upload",
            "Upload shipment documents"
        ),
        (
            "document.update",
            "Update shipment documents"
        ),
        (
            "document.delete",
            "Delete shipment documents"
        ),

        (
            "finance.view",
            "View financial information"
        ),

        (
            "customs.view",
            "View customs information"
        ),
        (
            "customs.update",
            "Update customs information"
        ),

        (
            "organization.view",
            "View organization information"
        ),
        (
            "organization.manage",
            "Manage organization settings"
        ),

        (
            "role.view",
            "View roles"
        ),
        (
            "role.manage",
            "Create, update and manage roles and permissions"
        ),
    ]

    permissions_table = sa.table(
        "permissions",
        sa.column("name", sa.String),
        sa.column("description", sa.String),
        sa.column("created_at", sa.DateTime),
    )

    op.execute(
    """
    INSERT INTO permissions (name, description, created_at)
    VALUES
        ('shipment.view', 'View shipments', NOW()),
        ('shipment.create', 'Create shipments', NOW()),
        ('shipment.update', 'Update shipment information', NOW()),
        ('shipment.assign', 'Assign shipments to employees', NOW()),
        ('shipment.delete', 'Delete shipments', NOW()),

        ('customer.view', 'View customers', NOW()),
        ('customer.create', 'Create customers', NOW()),
        ('customer.update', 'Update customer information', NOW()),

        ('job.view', 'View jobs', NOW()),
        ('job.create', 'Create jobs', NOW()),
        ('job.update', 'Update jobs', NOW()),

        ('employee.view', 'View employees', NOW()),
        ('employee.manage', 'Create, update and deactivate employees', NOW()),

        ('task.view', 'View tasks', NOW()),
        ('task.create', 'Create tasks', NOW()),
        ('task.update', 'Update tasks', NOW()),
        ('task.assign', 'Assign tasks to employees', NOW()),

        ('document.view', 'View shipment documents', NOW()),
        ('document.upload', 'Upload shipment documents', NOW()),
        ('document.update', 'Update shipment documents', NOW()),
        ('document.delete', 'Delete shipment documents', NOW()),

        ('finance.view', 'View financial information', NOW()),

        ('customs.view', 'View customs information', NOW()),
        ('customs.update', 'Update customs information', NOW()),

        ('organization.view', 'View organization information', NOW()),
        ('organization.manage', 'Manage organization settings', NOW()),

        ('role.view', 'View roles', NOW()),
        ('role.manage', 'Create, update and manage roles and permissions', NOW());
    """
)


def downgrade() -> None:
    op.drop_index(
        "ix_role_permissions_permission_id",
        table_name="role_permissions",
    )

    op.drop_index(
        "ix_role_permissions_role_id",
        table_name="role_permissions",
    )

    op.drop_constraint(
        "fk_role_permissions_permission_id_permissions",
        "role_permissions",
        type_="foreignkey",
    )

    op.drop_constraint(
        "fk_role_permissions_role_id_roles",
        "role_permissions",
        type_="foreignkey",
    )

    op.drop_table("role_permissions")

    op.drop_index(
        "ix_permissions_name",
        table_name="permissions",
    )

    op.drop_table("permissions")
