"""Attachment domain database models."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.attachment.constants import SCAN_STATUS_PENDING
from src.tenant.models import TenantableBase

if TYPE_CHECKING:
    from src.auth.models import AuthUser
    from src.transaction.models import Transaction


class TransactionAttachment(TenantableBase):
    """A document attached to a transaction — receipt, invoice, notes."""

    __tablename__ = "transaction_attachment"
    __table_args__ = (
        Index(
            "ix_transaction_attachment_tenant_transaction",
            "tenant_id",
            "transaction_id",
        ),
        Index(
            "ix_transaction_attachment_scan_status",
            "scan_status",
            "created_at",
        ),
    )

    transaction_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("transaction.id", ondelete="CASCADE"),
        nullable=False,
    )

    # File metadata
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)

    # Object storage coordinates. Keys are tenant/transaction-scoped UUIDs
    # so original filenames never leak into the bucket and collisions are
    # impossible.
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    storage_bucket: Mapped[str] = mapped_column(String(100), nullable=False)

    # Malware scan state machine: pending -> scanning -> clean | infected | error
    scan_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=SCAN_STATUS_PENDING
    )
    scan_completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    scan_details: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Asynchronous scanner correlation id. Populated the moment we enqueue
    # the scan with the external microservice; used to match the signed
    # webhook callback back to this row. Indexed so the webhook handler
    # can resolve it in O(log n).
    scan_job_id: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True, unique=True
    )

    uploaded_by_user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("auth_user.id"),
        nullable=False,
    )

    # Relationships
    transaction: Mapped["Transaction"] = relationship(  # noqa: F821
        "Transaction", lazy="selectin"
    )
    uploaded_by: Mapped["AuthUser"] = relationship(  # noqa: F821
        "AuthUser", lazy="selectin"
    )
