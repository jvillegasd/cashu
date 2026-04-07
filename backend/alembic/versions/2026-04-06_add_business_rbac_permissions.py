"""add_business_rbac_permissions

Revision ID: a7c91d4e2f80
Revises: 78eed6ad601f
Create Date: 2026-04-06 00:00:00.000000

Adds 24 business permissions for the account, category, transaction, budget,
recurrent, dashboard, and notification modules. Grants every business
permission to the admin and tenant_owner roles, and grants the read-only
subset to the user role.

Idempotent: uses ON CONFLICT DO NOTHING so re-running or running on a database
that already has some of these permissions (e.g., from prior dev test data) is
safe. Looks up role and permission IDs by name rather than relying on hardcoded
values.
"""

from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "a7c91d4e2f80"
down_revision: Union[str, Sequence[str], None] = "78eed6ad601f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# (name, description) pairs — IDs are auto-assigned
PERMISSIONS = [
    ("read_account", "Permiso para leer cuentas"),
    ("create_account", "Permiso para crear cuentas"),
    ("update_account", "Permiso para actualizar cuentas"),
    ("delete_account", "Permiso para eliminar, cerrar o reabrir cuentas"),
    ("read_category", "Permiso para leer categorías y grupos de categorías"),
    ("create_category", "Permiso para crear categorías y grupos"),
    ("update_category", "Permiso para actualizar categorías y grupos"),
    ("delete_category", "Permiso para eliminar categorías y grupos"),
    ("read_transaction", "Permiso para leer transacciones"),
    ("create_transaction", "Permiso para crear transacciones"),
    ("update_transaction", "Permiso para actualizar transacciones"),
    ("delete_transaction", "Permiso para eliminar transacciones"),
    ("export_transaction", "Permiso para exportar transacciones a CSV"),
    ("import_transaction", "Permiso para importar transacciones desde CSV"),
    ("read_budget", "Permiso para leer asignaciones de presupuesto"),
    ("create_budget", "Permiso para crear o asignar presupuestos"),
    ("update_budget", "Permiso para actualizar presupuestos"),
    ("delete_budget", "Permiso para eliminar o limpiar presupuestos"),
    ("read_recurrent", "Permiso para leer transacciones recurrentes"),
    ("create_recurrent", "Permiso para crear transacciones recurrentes"),
    ("update_recurrent", "Permiso para actualizar transacciones recurrentes"),
    ("delete_recurrent", "Permiso para eliminar transacciones recurrentes"),
    ("read_dashboard", "Permiso para ver el dashboard"),
    ("manage_notifications", "Permiso para gestionar notificaciones del usuario"),
]

# Read-only subset granted to the `user` role
USER_ROLE_PERMISSION_NAMES = [
    "read_account",
    "read_category",
    "read_transaction",
    "export_transaction",
    "read_budget",
    "read_recurrent",
    "read_dashboard",
    "manage_notifications",
]

ALL_PERMISSION_NAMES = [name for name, _ in PERMISSIONS]


def _quote(value: str) -> str:
    """Escape single quotes for safe SQL inlining."""
    return value.replace("'", "''")


def upgrade() -> None:
    """Insert business permissions and role-permission mappings."""
    permission_values = ", ".join(
        f"('{_quote(name)}', '{_quote(desc)}', NOW())" for name, desc in PERMISSIONS
    )
    op.execute(
        f"""
        INSERT INTO security_permission (name, description, created_at)
        VALUES {permission_values}
        ON CONFLICT (name) DO NOTHING
        """
    )

    # Grant all business permissions to admin and tenant_owner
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
    """Remove business permissions and their role-permission mappings."""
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
