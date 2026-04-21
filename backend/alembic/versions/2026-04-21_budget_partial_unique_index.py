"""budget: partial unique index ignoring soft-deleted rows

Revision ID: 2d1f3c7e5b21
Revises: c6a2f39db9e1
Create Date: 2026-04-21 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "2d1f3c7e5b21"
down_revision: Union[str, Sequence[str], None] = "c6a2f39db9e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "uq_budget_month_category_tenant", "budget", type_="unique"
    )
    op.create_index(
        "uq_budget_month_category_tenant_active",
        "budget",
        ["month", "category_id", "tenant_id"],
        unique=True,
        postgresql_where="deleted_at IS NULL",
    )


def downgrade() -> None:
    op.drop_index("uq_budget_month_category_tenant_active", table_name="budget")
    op.create_unique_constraint(
        "uq_budget_month_category_tenant",
        "budget",
        ["month", "category_id", "tenant_id"],
    )
