"""move period config to tenant

Adds budget_period_type/anchor/interval to tenant; drops the same
columns from user_setting. No backfill — existing tenants land on
the monthly default and admins can re-pick under tenant settings.

Revision ID: f9c4e2a8d31b
Revises: b25bfb6f70dc
Create Date: 2026-04-25 14:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "f9c4e2a8d31b"
down_revision: Union[str, Sequence[str], None] = "b25bfb6f70dc"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "tenant",
        sa.Column(
            "budget_period_type",
            sa.String(length=20),
            nullable=False,
            server_default="monthly",
        ),
    )
    op.add_column(
        "tenant",
        sa.Column(
            "budget_period_anchor",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.add_column(
        "tenant",
        sa.Column(
            "budget_period_interval",
            sa.Integer(),
            nullable=False,
            server_default="1",
        ),
    )

    op.drop_column("user_setting", "budget_period_type")
    op.drop_column("user_setting", "budget_period_anchor")
    op.drop_column("user_setting", "budget_period_interval")


def downgrade() -> None:
    op.add_column(
        "user_setting",
        sa.Column(
            "budget_period_type",
            sa.String(length=20),
            nullable=False,
            server_default="monthly",
        ),
    )
    op.add_column(
        "user_setting",
        sa.Column(
            "budget_period_anchor",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.add_column(
        "user_setting",
        sa.Column(
            "budget_period_interval",
            sa.Integer(),
            nullable=False,
            server_default="1",
        ),
    )

    op.drop_column("tenant", "budget_period_type")
    op.drop_column("tenant", "budget_period_anchor")
    op.drop_column("tenant", "budget_period_interval")
