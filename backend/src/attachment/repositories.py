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
