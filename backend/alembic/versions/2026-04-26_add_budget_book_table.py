"""add budget book table

Revision ID: c7e8f9012ab3
Revises: f9c4e2a8d31b
Create Date: 2026-04-26 10:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c7e8f9012ab3"
down_revision: Union[str, Sequence[str], None] = "f9c4e2a8d31b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "budget_book",
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "period_type",
            sa.String(length=20),
            nullable=False,
            server_default="monthly",
        ),
        sa.Column("period_anchor", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "period_interval",
            sa.Integer(),
            nullable=False,
            server_default="1",
        ),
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
        sa.ForeignKeyConstraint(["user_id"], ["auth_user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_budget_book_deleted_at",
        "budget_book",
        ["deleted_at"],
        unique=False,
    )
    op.create_index(
        "uq_budget_book_user_active",
        "budget_book",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_budget_book_user_active", table_name="budget_book")
    op.drop_index("ix_budget_book_deleted_at", table_name="budget_book")
    op.drop_table("budget_book")
