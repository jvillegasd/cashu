"""add_notification_table_and_user_prefs

Revision ID: f99b826dcf70
Revises: 3bdb974fad6e
Create Date: 2026-04-02 05:41:07.701423

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f99b826dcf70"
down_revision: Union[str, Sequence[str], None] = "3bdb974fad6e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "notification",
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("type", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("message", sa.String(length=500), nullable=True),
        sa.Column("icon", sa.String(length=50), nullable=False),
        sa.Column("icon_color", sa.String(length=50), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reference_type", sa.String(length=50), nullable=True),
        sa.Column("reference_id", sa.BigInteger(), nullable=True),
        sa.Column("dedup_key", sa.String(length=100), nullable=True),
        sa.Column(
            "id",
            sa.BigInteger(),
            sa.Identity(always=False),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["auth_user.id"],
            name=op.f("notification_user_id_auth_user_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("notification_pkey")),
    )
    op.create_index(
        "ix_notification_dedup",
        "notification",
        ["user_id", "dedup_key"],
        unique=True,
        postgresql_where="deleted_at IS NULL AND dedup_key IS NOT NULL",
    )
    op.create_index(
        "ix_notification_user_created",
        "notification",
        ["user_id", "created_at", "deleted_at"],
        unique=False,
    )
    op.create_index(
        "ix_notification_user_unread",
        "notification",
        ["user_id", "is_read", "deleted_at"],
        unique=False,
    )
    op.create_index(
        op.f("notification_category_idx"), "notification", ["category"], unique=False
    )
    op.create_index(
        op.f("notification_deleted_at_idx"),
        "notification",
        ["deleted_at"],
        unique=False,
    )
    op.create_index(
        op.f("notification_user_id_idx"), "notification", ["user_id"], unique=False
    )
    op.add_column(
        "user_setting",
        sa.Column(
            "notify_payment_reminders",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.add_column(
        "user_setting",
        sa.Column(
            "notify_transaction_events",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.add_column(
        "user_setting",
        sa.Column(
            "notify_budget_alerts",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.add_column(
        "user_setting",
        sa.Column(
            "notify_account_events",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("user_setting", "notify_account_events")
    op.drop_column("user_setting", "notify_budget_alerts")
    op.drop_column("user_setting", "notify_transaction_events")
    op.drop_column("user_setting", "notify_payment_reminders")
    op.drop_index(op.f("notification_user_id_idx"), table_name="notification")
    op.drop_index(op.f("notification_deleted_at_idx"), table_name="notification")
    op.drop_index(op.f("notification_category_idx"), table_name="notification")
    op.drop_index("ix_notification_user_unread", table_name="notification")
    op.drop_index("ix_notification_user_created", table_name="notification")
    op.drop_index(
        "ix_notification_dedup",
        table_name="notification",
        postgresql_where="deleted_at IS NULL AND dedup_key IS NOT NULL",
    )
    op.drop_table("notification")
