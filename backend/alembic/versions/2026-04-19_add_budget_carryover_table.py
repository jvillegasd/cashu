"""add budget_carryover table

Revision ID: c6a2f39db9e1
Revises: 33fe75252b1c
Create Date: 2026-04-19 10:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c6a2f39db9e1"
down_revision: Union[str, Sequence[str], None] = "33fe75252b1c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "budget_carryover",
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("accumulated", sa.Numeric(19, 4), nullable=False),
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
        sa.ForeignKeyConstraint(["category_id"], ["category.id"]),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "tenant_id",
            "category_id",
            "period_start",
            name="uq_budget_carryover_tenant_category_period",
        ),
    )
    op.create_index(
        "ix_budget_carryover_deleted_at",
        "budget_carryover",
        ["deleted_at"],
        unique=False,
    )
    op.create_index(
        "ix_budget_carryover_tenant_id",
        "budget_carryover",
        ["tenant_id"],
        unique=False,
    )
    op.create_index(
        "ix_budget_carryover_tenant_category_period_desc",
        "budget_carryover",
        ["tenant_id", "category_id", "period_start"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_budget_carryover_tenant_category_period_desc",
        table_name="budget_carryover",
    )
    op.drop_index("ix_budget_carryover_tenant_id", table_name="budget_carryover")
    op.drop_index("ix_budget_carryover_deleted_at", table_name="budget_carryover")
    op.drop_table("budget_carryover")
