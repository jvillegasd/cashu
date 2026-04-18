"""merge exchange rate and budget period heads

Revision ID: 33fe75252b1c
Revises: 07dccbcf1b94, b3c5d7e9f1a3
Create Date: 2026-04-18 18:58:17.553370

"""

from typing import Sequence, Union



# revision identifiers, used by Alembic.
revision: str = "33fe75252b1c"
down_revision: Union[str, Sequence[str], None] = ("07dccbcf1b94", "b3c5d7e9f1a3")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
