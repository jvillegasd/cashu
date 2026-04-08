"""add transaction_attachment table and attachment permissions

Revision ID: c9d42f8b15e7
Revises: a7c91d4e2f80
Create Date: 2026-04-07 00:00:00.000000

Creates the ``transaction_attachment`` table and seeds the three new RBAC
permissions (read / create / delete) for the attachment domain. The
permissions are granted to the admin and tenant_owner roles; the read
permission is additionally granted to the user role so read-only members
can still see attached receipts.

Idempotent: the permission inserts use NOT EXISTS guards so re-running
the migration after a partial failure is safe.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c9d42f8b15e7"
down_revision: Union[str, Sequence[str], None] = "a7c91d4e2f80"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


ATTACHMENT_PERMISSIONS = [
    (
        "read_transaction_attachment",
        "Permiso para leer adjuntos de transacciones",
    ),
    (
        "create_transaction_attachment",
        "Permiso para subir adjuntos a transacciones",
    ),
    (
        "delete_transaction_attachment",
        "Permiso para eliminar adjuntos de transacciones",
    ),
]

USER_ROLE_PERMISSION_NAMES = ["read_transaction_attachment"]
ALL_PERMISSION_NAMES = [name for name, _ in ATTACHMENT_PERMISSIONS]


def _quote(value: str) -> str:
    """Escape single quotes for safe SQL inlining."""
    return value.replace("'", "''")


def upgrade() -> None:
    """Create the attachment table and seed RBAC rows."""
    op.create_table(
        "transaction_attachment",
        sa.Column(
            "id",
            sa.BigInteger(),
            sa.Identity(always=False),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column("transaction_id", sa.Integer(), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("storage_key", sa.String(length=500), nullable=False),
        sa.Column("storage_bucket", sa.String(length=100), nullable=False),
        sa.Column(
            "scan_status",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'pending'"),
        ),
        sa.Column(
            "scan_completed_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column("scan_details", sa.String(length=500), nullable=True),
        sa.Column("uploaded_by_user_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("transaction_attachment_pkey")),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenant.id"],
            name=op.f("transaction_attachment_tenant_id_tenant_fkey"),
        ),
        sa.ForeignKeyConstraint(
            ["transaction_id"],
            ["transaction.id"],
            name=op.f("transaction_attachment_transaction_id_transaction_fkey"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by_user_id"],
            ["auth_user.id"],
            name=op.f("transaction_attachment_uploaded_by_user_id_auth_user_fkey"),
        ),
        sa.UniqueConstraint(
            "storage_key",
            name=op.f("transaction_attachment_storage_key_key"),
        ),
    )
    op.create_index(
        op.f("transaction_attachment_deleted_at_idx"),
        "transaction_attachment",
        ["deleted_at"],
        unique=False,
    )
    op.create_index(
        op.f("transaction_attachment_tenant_id_idx"),
        "transaction_attachment",
        ["tenant_id"],
        unique=False,
    )
    op.create_index(
        "ix_transaction_attachment_tenant_transaction",
        "transaction_attachment",
        ["tenant_id", "transaction_id"],
        unique=False,
    )
    op.create_index(
        "ix_transaction_attachment_scan_status",
        "transaction_attachment",
        ["scan_status", "created_at"],
        unique=False,
    )

    permission_values = ", ".join(
        f"('{_quote(name)}', '{_quote(desc)}', NOW())"
        for name, desc in ATTACHMENT_PERMISSIONS
    )
    op.execute(
        f"""
        INSERT INTO security_permission (name, description, created_at)
        VALUES {permission_values}
        ON CONFLICT (name) DO NOTHING
        """
    )

    all_names_sql = ", ".join(f"'{_quote(name)}'" for name in ALL_PERMISSION_NAMES)
    user_names_sql = ", ".join(
        f"'{_quote(name)}'" for name in USER_ROLE_PERMISSION_NAMES
    )

    op.execute(
        f"""
        INSERT INTO security_role_permission (role_id, permission_id, created_at)
        SELECT r.id, p.id, NOW()
        FROM security_role r
        CROSS JOIN security_permission p
        WHERE r.name IN ('admin', 'tenant_owner')
          AND p.name IN ({all_names_sql})
          AND NOT EXISTS (
            SELECT 1 FROM security_role_permission srp
            WHERE srp.role_id = r.id AND srp.permission_id = p.id
          )
        """
    )

    op.execute(
        f"""
        INSERT INTO security_role_permission (role_id, permission_id, created_at)
        SELECT r.id, p.id, NOW()
        FROM security_role r
        CROSS JOIN security_permission p
        WHERE r.name = 'user'
          AND p.name IN ({user_names_sql})
          AND NOT EXISTS (
            SELECT 1 FROM security_role_permission srp
            WHERE srp.role_id = r.id AND srp.permission_id = p.id
          )
        """
    )


def downgrade() -> None:
    """Drop the attachment table and remove the three RBAC permissions."""
    all_names_sql = ", ".join(f"'{_quote(name)}'" for name in ALL_PERMISSION_NAMES)

    op.execute(
        f"""
        DELETE FROM security_role_permission
        WHERE permission_id IN (
            SELECT id FROM security_permission WHERE name IN ({all_names_sql})
        )
        """
    )
    op.execute(
        f"DELETE FROM security_permission WHERE name IN ({all_names_sql})"
    )

    op.drop_index(
        "ix_transaction_attachment_scan_status", table_name="transaction_attachment"
    )
    op.drop_index(
        "ix_transaction_attachment_tenant_transaction",
        table_name="transaction_attachment",
    )
    op.drop_index(
        op.f("transaction_attachment_tenant_id_idx"),
        table_name="transaction_attachment",
    )
    op.drop_index(
        op.f("transaction_attachment_deleted_at_idx"),
        table_name="transaction_attachment",
    )
    op.drop_table("transaction_attachment")
