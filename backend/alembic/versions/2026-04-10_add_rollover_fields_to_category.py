"""add rollover fields to category

Revision ID: f1a3b5c7d920
Revises: e4b2a8f6d931
Create Date: 2026-04-10 00:00:00.000000

Adds ``rollover_type`` (VARCHAR(20), default 'none') and
``rollover_start_month`` (DATE, nullable) to the ``category`` table
to support per-category budget rollover.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "f1a3b5c7d920"
down_revision: Union[str, None] = "e4b2a8f6d931"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "category",
        sa.Column(
            "rollover_type",
            sa.String(20),
            nullable=False,
            server_default="none",
        ),
    )
    op.add_column(
        "category",
        sa.Column("rollover_start_month", sa.Date(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("category", "rollover_start_month")
    op.drop_column("category", "rollover_type")
