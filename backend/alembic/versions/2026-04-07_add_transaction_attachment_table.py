"""add transaction_attachment table

Revision ID: c9d42f8b15e7
Revises: a7c91d4e2f80
Create Date: 2026-04-07 00:00:00.000000

Creates the ``transaction_attachment`` table with its foreign keys and
indexes. The RBAC permissions for the attachment domain
(``read_transaction_attachment``, ``create_transaction_attachment``,
``delete_transaction_attachment``) are *not* created here — the project
convention is to load RBAC rows via the JSON seeder under
``backend/seeds/`` rather than mixing data inserts into schema
migrations.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c9d42f8b15e7"
down_revision: Union[str, Sequence[str], None] = "a7c91d4e2f80"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the attachment table."""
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


def downgrade() -> None:
    """Drop the attachment table."""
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
