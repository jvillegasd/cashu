"""add_theme_to_user_setting

Revision ID: 3bdb974fad6e
Revises: 7e931700b716
Create Date: 2026-04-01 08:37:14.891684

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "3bdb974fad6e"
down_revision: Union[str, Sequence[str], None] = "7e931700b716"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "user_setting",
        sa.Column(
            "theme",
            sa.String(length=10),
            nullable=False,
            server_default="system",
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("user_setting", "theme")
