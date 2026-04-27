"""add last_extended_through to budget

Revision ID: 3176049e9438
Revises: 7d2f1b9a6c43
Create Date: 2026-04-26 23:28:40.856755

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "3176049e9438"
down_revision: Union[str, Sequence[str], None] = "7d2f1b9a6c43"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add nullable ``last_extended_through`` column to ``budget``.

    Null on existing rows means "never materialized by the new cron yet";
    the next nightly run materializes the rolling window and stamps the
    column. No backfill needed — the lazy first-touch path also works."""
    op.add_column(
        "budget",
        sa.Column("last_extended_through", sa.Date(), nullable=True),
    )


def downgrade() -> None:
    """Drop the column."""
    op.drop_column("budget", "last_extended_through")
