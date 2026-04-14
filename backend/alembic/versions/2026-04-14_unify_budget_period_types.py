"""unify budget period types to monthly and days

Revision ID: b3c5d7e9f1a3
Revises: a2b4c6d8e0f2
Create Date: 2026-04-14 12:00:00.000000

Replaces ``weekly``, ``biweekly``, and ``custom_days`` period types with
a single ``days`` type.  The ``interval`` column is adjusted so it
represents the exact day count for the ``days`` type and month count
for the ``monthly`` type.
"""

from typing import Sequence, Union

from alembic import op

revision: str = "b3c5d7e9f1a3"
down_revision: Union[str, None] = "a2b4c6d8e0f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # weekly with interval=1 → days with interval=7
    op.execute(
        "UPDATE user_setting SET budget_period_type = 'days', "
        "budget_period_interval = 7 "
        "WHERE budget_period_type = 'weekly' AND budget_period_interval = 1"
    )
    # weekly with interval>1 → days with interval=7*N
    op.execute(
        "UPDATE user_setting SET budget_period_type = 'days', "
        "budget_period_interval = budget_period_interval * 7 "
        "WHERE budget_period_type = 'weekly' AND budget_period_interval > 1"
    )
    # biweekly → days with interval=14
    op.execute(
        "UPDATE user_setting SET budget_period_type = 'days', "
        "budget_period_interval = 14 "
        "WHERE budget_period_type = 'biweekly'"
    )
    # custom_days → days (interval already correct)
    op.execute(
        "UPDATE user_setting SET budget_period_type = 'days' "
        "WHERE budget_period_type = 'custom_days'"
    )


def downgrade() -> None:
    # Best-effort reverse: 7-day → weekly, 14-day → biweekly, others → custom_days
    op.execute(
        "UPDATE user_setting SET budget_period_type = 'weekly', "
        "budget_period_interval = 1 "
        "WHERE budget_period_type = 'days' AND budget_period_interval = 7"
    )
    op.execute(
        "UPDATE user_setting SET budget_period_type = 'biweekly', "
        "budget_period_interval = 1 "
        "WHERE budget_period_type = 'days' AND budget_period_interval = 14"
    )
    op.execute(
        "UPDATE user_setting SET budget_period_type = 'custom_days' "
        "WHERE budget_period_type = 'days'"
    )
