"""make_start_date_not_null

Revision ID: 6c9b0d7c59cb
Revises: 3a3b7fdfa1e7
Create Date: 2026-03-25 17:51:50.763213

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "6c9b0d7c59cb"
down_revision: Union[str, Sequence[str], None] = "3a3b7fdfa1e7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Backfill nulls with anchor_date before making NOT NULL
    op.execute(
        "UPDATE recurrent_transaction SET start_date = anchor_date WHERE start_date IS NULL"
    )
    op.alter_column("recurrent_transaction", "start_date", nullable=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column("recurrent_transaction", "start_date", nullable=True)
