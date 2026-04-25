"""add budget_pool_balance table

Revision ID: a4e1d8f2c91b
Revises: c6a2f39db9e1
Create Date: 2026-04-25 12:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a4e1d8f2c91b"
down_revision: Union[str, Sequence[str], None] = "c6a2f39db9e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "budget_pool_balance",
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("deposits", sa.Numeric(19, 4), nullable=False),
        sa.Column("withdrawals", sa.Numeric(19, 4), nullable=False),
        sa.Column("carryover_in", sa.Numeric(19, 4), nullable=False),
        sa.Column("carryover_out", sa.Numeric(19, 4), nullable=False),
        sa.Column(
            "computed_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "tenant_id",
            "period_start",
            name="uq_budget_pool_balance_tenant_period",
        ),
    )
    op.create_index(
        "ix_budget_pool_balance_deleted_at",
        "budget_pool_balance",
        ["deleted_at"],
        unique=False,
    )
    op.create_index(
        "ix_budget_pool_balance_tenant_id",
        "budget_pool_balance",
        ["tenant_id"],
        unique=False,
    )
    op.create_index(
        "ix_budget_pool_balance_tenant_period_desc",
        "budget_pool_balance",
        ["tenant_id", "period_start"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_budget_pool_balance_tenant_period_desc",
        table_name="budget_pool_balance",
    )
    op.drop_index("ix_budget_pool_balance_tenant_id", table_name="budget_pool_balance")
    op.drop_index("ix_budget_pool_balance_deleted_at", table_name="budget_pool_balance")
    op.drop_table("budget_pool_balance")
