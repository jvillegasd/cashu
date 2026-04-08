"""add scan_job_id column to transaction_attachment

Revision ID: e4b2a8f6d931
Revises: c9d42f8b15e7
Create Date: 2026-04-07 12:00:00.000000

Adds a nullable, unique ``scan_job_id`` column so the webhook handler can
resolve incoming callbacks from the async malware-scanner microservice
back to the originating attachment row. The scanner is the source of
truth for job ids — cashu just stores what it gets back from the enqueue
POST and uses it again when the webhook lands.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e4b2a8f6d931"
down_revision: Union[str, Sequence[str], None] = "c9d42f8b15e7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "transaction_attachment",
        sa.Column("scan_job_id", sa.String(length=64), nullable=True),
    )
    op.create_unique_constraint(
        op.f("transaction_attachment_scan_job_id_key"),
        "transaction_attachment",
        ["scan_job_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("transaction_attachment_scan_job_id_key"),
        "transaction_attachment",
        type_="unique",
    )
    op.drop_column("transaction_attachment", "scan_job_id")
