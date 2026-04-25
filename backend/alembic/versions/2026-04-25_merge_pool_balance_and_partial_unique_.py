"""merge pool balance and partial unique index branches

Revision ID: b25bfb6f70dc
Revises: 2d1f3c7e5b21, a4e1d8f2c91b
Create Date: 2026-04-25 18:17:53.554603

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b25bfb6f70dc'
down_revision: Union[str, Sequence[str], None] = ('2d1f3c7e5b21', 'a4e1d8f2c91b')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
