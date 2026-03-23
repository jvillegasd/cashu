"""change refresh_token uuid from pk to unique indexed column

Revision ID: 05a45a1c7682
Revises: cd5cb894f251
Create Date: 2026-03-23 16:08:52.589733

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "05a45a1c7682"
down_revision: Union[str, Sequence[str], None] = "cd5cb894f251"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint("auth_refresh_token_pkey", "auth_refresh_token", type_="primary")
    op.create_primary_key("auth_refresh_token_pkey", "auth_refresh_token", ["id"])
    op.create_index(
        op.f("auth_refresh_token_uuid_idx"), "auth_refresh_token", ["uuid"], unique=True
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("auth_refresh_token_uuid_idx"), table_name="auth_refresh_token")
    op.drop_constraint("auth_refresh_token_pkey", "auth_refresh_token", type_="primary")
    op.create_primary_key(
        "auth_refresh_token_pkey", "auth_refresh_token", ["uuid", "id"]
    )
