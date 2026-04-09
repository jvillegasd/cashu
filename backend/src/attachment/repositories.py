"""Attachment domain repository."""

from typing import TYPE_CHECKING

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from src.attachment.models import TransactionAttachment
from src.tenant.repositories import TenantableRepository

if TYPE_CHECKING:
    from src.audit.context import AuditContext


class TransactionAttachmentRepository(TenantableRepository[TransactionAttachment]):
    def __init__(
        self,
        session: AsyncSession,
        tenant_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(
            TransactionAttachment, session, tenant_id, audit_context=audit_context
        )

    async def count_for_transaction(self, transaction_id: int) -> int:
        """Count live attachments for a transaction in this tenant."""
        stmt = select(func.count()).where(
            TransactionAttachment.transaction_id == transaction_id,
            TransactionAttachment.tenant_id == self._tenant_id,
            TransactionAttachment.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return int(result.scalar_one())

    async def list_for_transaction(
        self, transaction_id: int
    ) -> list[TransactionAttachment]:
        """Return all live attachments for a transaction ordered by newest first."""
        stmt = (
            select(TransactionAttachment)
            .where(
                TransactionAttachment.transaction_id == transaction_id,
                TransactionAttachment.tenant_id == self._tenant_id,
                TransactionAttachment.deleted_at.is_(None),
            )
            .order_by(TransactionAttachment.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def find_by_scan_job_id(
        session: AsyncSession, scan_job_id: str
    ) -> TransactionAttachment | None:
        """Look up an attachment by its scanner-assigned job id.

        Intentionally **tenant-agnostic**: the webhook handler has no way to
        know the tenant in advance — it must infer it from the matched row.
        Callers should treat the returned ``tenant_id`` as the source of
        truth and open a tenant-scoped UoW with it for any subsequent writes.
        ``scan_job_id`` is globally unique (enforced at the DB level) so
        there is no cross-tenant leakage.
        """
        stmt = select(TransactionAttachment).where(
            TransactionAttachment.scan_job_id == scan_job_id,
            TransactionAttachment.deleted_at.is_(None),
        )
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
