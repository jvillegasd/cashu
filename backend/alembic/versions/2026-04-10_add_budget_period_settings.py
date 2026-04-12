"""add budget period settings to user_setting

Revision ID: a2b4c6d8e0f2
Revises: f1a3b5c7d920
Create Date: 2026-04-10 12:00:00.000000

Adds ``budget_period_type``, ``budget_period_anchor``, and
``budget_period_interval`` to the ``user_setting`` table to support
custom budget periods (weekly, bi-weekly, custom days).
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a2b4c6d8e0f2"
down_revision: Union[str, None] = "f1a3b5c7d920"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_setting",
        sa.Column(
            "budget_period_type",
            sa.String(20),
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


def downgrade() -> None:
    op.drop_column("user_setting", "budget_period_interval")
    op.drop_column("user_setting", "budget_period_anchor")
    op.drop_column("user_setting", "budget_period_type")
