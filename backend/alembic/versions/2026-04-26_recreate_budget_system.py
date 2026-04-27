"""recreate budget system

Revision ID: 7d2f1b9a6c43
Revises: 07dccbcf1b94
Create Date: 2026-04-26 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "7d2f1b9a6c43"
down_revision: Union[str, Sequence[str], None] = "07dccbcf1b94"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_table("budget")

    op.create_table(
        "budget",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column(
            "period_type",
            sa.String(length=20),
            server_default="monthly",
            nullable=False,
        ),
        sa.Column("period_anchor", sa.Date(), nullable=True),
        sa.Column("period_interval", sa.Integer(), server_default="1", nullable=False),
        sa.Column(
            "base_income_mode",
            sa.String(length=20),
            server_default="expected",
            nullable=False,
        ),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column(
            "primary_currency",
            sa.String(length=3),
            server_default="USD",
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_budget_deleted_at", "budget", ["deleted_at"])
    op.create_index("ix_budget_tenant_id", "budget", ["tenant_id"])
    op.create_index(
        "uq_budget_tenant_active",
        "budget",
        ["tenant_id"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    op.create_table(
        "budget_period",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("budget_id", sa.Integer(), nullable=False),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.ForeignKeyConstraint(["budget_id"], ["budget.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_budget_period_deleted_at", "budget_period", ["deleted_at"])
    op.create_index(
        "ix_budget_period_budget_start", "budget_period", ["budget_id", "period_start"]
    )
    op.create_index(
        "uq_budget_period_budget_start_active",
        "budget_period",
        ["budget_id", "period_start"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    op.create_table(
        "budget_category",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("budget_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column(
            "rollover_type", sa.String(length=20), server_default="none", nullable=False
        ),
        sa.Column("rollover_start_period_id", sa.Integer(), nullable=True),
        sa.Column("display_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.ForeignKeyConstraint(["budget_id"], ["budget.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["category_id"], ["category.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["rollover_start_period_id"], ["budget_period.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_budget_category_deleted_at", "budget_category", ["deleted_at"])
    op.create_index("ix_budget_category_budget", "budget_category", ["budget_id"])
    op.create_index(
        "uq_budget_category_budget_category_active",
        "budget_category",
        ["budget_id", "category_id"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    op.create_table(
        "budget_category_allocation",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("budget_period_id", sa.Integer(), nullable=False),
        sa.Column("budget_category_id", sa.Integer(), nullable=False),
        sa.Column("budgeted", sa.Numeric(19, 4), server_default="0", nullable=False),
        sa.Column("activity", sa.Numeric(19, 4), server_default="0", nullable=False),
        sa.Column(
            "recurring_activity", sa.Numeric(19, 4), server_default="0", nullable=False
        ),
        sa.Column(
            "other_activity", sa.Numeric(19, 4), server_default="0", nullable=False
        ),
        sa.Column(
            "carryover_in", sa.Numeric(19, 4), server_default="0", nullable=False
        ),
        sa.Column(
            "available",
            sa.Numeric(19, 4),
            sa.Computed("budgeted + activity + carryover_in", persisted=True),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["budget_period_id"], ["budget_period.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["budget_category_id"], ["budget_category.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_budget_category_allocation_deleted_at",
        "budget_category_allocation",
        ["deleted_at"],
    )
    op.create_index(
        "ix_budget_category_allocation_category_period",
        "budget_category_allocation",
        ["budget_category_id", "budget_period_id"],
    )
    op.create_index(
        "uq_budget_category_allocation_active",
        "budget_category_allocation",
        ["budget_period_id", "budget_category_id"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    # Seed one Budget per active tenant so the first request to /budget
    # doesn't 404. LATERAL picks a single deterministic user (lowest id)
    # to copy budget_name and primary_currency from; LEFT JOIN ... ON true
    # keeps tenants without users or settings, with COALESCE supplying
    # defaults. Periods and allocations are intentionally not seeded —
    # the daily materialization job and lazy first-touch handle those.
    op.execute(
        """
        INSERT INTO budget (
            tenant_id,
            name,
            period_type,
            period_interval,
            base_income_mode,
            starts_on,
            primary_currency
        )
        SELECT
            t.id,
            COALESCE(us.budget_name, 'Cashu'),
            'monthly',
            1,
            'expected',
            date_trunc('month', CURRENT_DATE)::date,
            COALESCE(us.primary_currency, 'USD')
        FROM tenant t
        LEFT JOIN LATERAL (
            SELECT budget_name, primary_currency
            FROM auth_user au
            JOIN user_setting us ON us.user_id = au.id
            WHERE au.tenant_id = t.id AND au.deleted_at IS NULL
            ORDER BY au.id
            LIMIT 1
        ) us ON true
        WHERE t.deleted_at IS NULL
        """
    )


def downgrade() -> None:
    op.drop_table("budget_category_allocation")
    op.drop_table("budget_category")
    op.drop_table("budget_period")
    op.drop_table("budget")

    op.create_table(
        "budget",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column("month", sa.Date(), nullable=False),
        sa.Column("budgeted", sa.Numeric(19, 4), nullable=False),
        sa.Column("activity", sa.Numeric(19, 4), nullable=False),
        sa.Column("available", sa.Numeric(19, 4), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["category_id"], ["category.id"]),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("budget_deleted_at_idx", "budget", ["deleted_at"])
    op.create_index("budget_month_idx", "budget", ["month"])
    op.create_index("budget_tenant_id_idx", "budget", ["tenant_id"])
    op.create_index("ix_budget_tenant_month", "budget", ["tenant_id", "month"])
