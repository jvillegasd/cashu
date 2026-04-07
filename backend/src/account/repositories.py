"""Account domain repository."""

from typing import TYPE_CHECKING, Optional

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from src.account.models import Account
from src.tenant.repositories import TenantableRepository

if TYPE_CHECKING:
    from src.audit.context import AuditContext


class AccountRepository(TenantableRepository[Account]):
    def __init__(
        self,
        session: AsyncSession,
        tenant_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(Account, session, tenant_id, audit_context=audit_context)

    async def count_active(self) -> int:
        """Count non-deleted, active accounts for this tenant."""
        stmt = select(Account).where(
            Account.tenant_id == self._tenant_id,
            Account.status == "active",
            Account.deleted_at.is_(None),
        )
        count_stmt = select(func.count()).select_from(stmt.subquery())
        result = await self._session.execute(count_stmt)
        return result.scalar_one()

    async def unset_default(self) -> None:
        """Clear is_default on all accounts for this tenant."""
        stmt = (
            update(Account)
            .where(
                Account.tenant_id == self._tenant_id,
                Account.is_default.is_(True),
                Account.deleted_at.is_(None),
            )
            .values(is_default=False)
        )
        await self._session.execute(stmt)
        await self._session.flush()

    async def find_default(self) -> Optional[Account]:
        """Find the default account for this tenant."""
        stmt = select(Account).where(
            Account.tenant_id == self._tenant_id,
            Account.is_default.is_(True),
            Account.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def find_oldest_active(self, exclude_id: int) -> Optional[Account]:
        """Find the oldest active account excluding a given ID."""
        stmt = (
            select(Account)
            .where(
                Account.tenant_id == self._tenant_id,
                Account.status == "active",
                Account.id != exclude_id,
                Account.deleted_at.is_(None),
            )
            .order_by(Account.created_at.asc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()
