"""add email_verified_at to auth_user

Revision ID: a1b2c3d4e5f6
Revises: ffcfcb6d29ff
Create Date: 2026-03-22 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = "ffcfcb6d29ff"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "auth_user",
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
    )
    # Backfill: mark all existing users as verified so they are not locked out
    op.execute(
        "UPDATE auth_user SET email_verified_at = NOW() WHERE email_verified_at IS NULL"
    )


def downgrade() -> None:
    op.drop_column("auth_user", "email_verified_at")
