from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Optional

from sqlalchemy import and_, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from src.notification.models import Notification
from src.tenant.repositories import TenantableRepository

if TYPE_CHECKING:
    from src.audit.context import AuditContext


class NotificationRepository(TenantableRepository[Notification]):
    """Notification repository scoped by tenant_id and user_id."""

    # Notifications are user-facing UI ephemera (in-app messages, read
    # markers, dedup cleanup) — not security-relevant data. Auditing every
    # write would drown the trail in low-signal noise the same way refresh
    # token rotation would. Anything notification-adjacent that *is* worth
    # auditing (e.g. a privacy erasure that wipes a user's notifications)
    # gets logged at the semantic layer via ``DATA_ERASURE``.
    __audit_skip__ = True

    def __init__(
        self,
        session: AsyncSession,
        tenant_id: int,
        user_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(Notification, session, tenant_id, audit_context=audit_context)
        self._user_id = user_id

    async def create(self, **kwargs) -> Notification:
        kwargs["user_id"] = self._user_id
        return await super().create(**kwargs)

    async def count_unread(self) -> int:
        result = await self._session.execute(
            select(func.count())
            .select_from(Notification)
            .where(
                and_(
                    Notification.tenant_id == self._tenant_id,
                    Notification.user_id == self._user_id,
                    Notification.is_read.is_(False),
                    Notification.deleted_at.is_(None),
                )
            )
        )
        return result.scalar_one()

    async def mark_all_as_read(self) -> int:
        now = datetime.now(UTC)
        result = await self._session.execute(
            update(Notification)
            .where(
                and_(
                    Notification.tenant_id == self._tenant_id,
                    Notification.user_id == self._user_id,
                    Notification.is_read.is_(False),
                    Notification.deleted_at.is_(None),
                )
            )
            .values(is_read=True, read_at=now)
        )
        await self._session.flush()
        return result.rowcount  # type: ignore[return-value]

    async def hard_delete_by_id(self, notification_id: int) -> None:
        await self._session.execute(
            delete(Notification).where(
                and_(
                    Notification.id == notification_id,
                    Notification.tenant_id == self._tenant_id,
                    Notification.user_id == self._user_id,
                )
            )
        )
        await self._session.flush()

    async def hard_delete_all(self) -> int:
        result = await self._session.execute(
            delete(Notification).where(
                and_(
                    Notification.tenant_id == self._tenant_id,
                    Notification.user_id == self._user_id,
                )
            )
        )
        await self._session.flush()
        return result.rowcount  # type: ignore[return-value]

    async def find_by_dedup_key(self, key: str) -> Optional[Notification]:
        result = await self._session.execute(
            select(Notification).where(
                and_(
                    Notification.user_id == self._user_id,
                    Notification.dedup_key == key,
                    Notification.deleted_at.is_(None),
                )
            )
        )
        return result.scalar_one_or_none()

    async def delete_older_than(self, days: int) -> int:
        cutoff = datetime.now(UTC) - timedelta(days=days)
        now = datetime.now(UTC)
        result = await self._session.execute(
            update(Notification)
            .where(
                and_(
                    Notification.tenant_id == self._tenant_id,
                    Notification.user_id == self._user_id,
                    Notification.created_at < cutoff,
                    Notification.deleted_at.is_(None),
                )
            )
            .values(deleted_at=now)
        )
        await self._session.flush()
        return result.rowcount  # type: ignore[return-value]

    @staticmethod
    async def bulk_soft_delete_older_than(session: AsyncSession, days: int) -> int:
        """Soft-delete all notifications older than N days across all tenants/users."""
        cutoff = datetime.now(UTC) - timedelta(days=days)
        now = datetime.now(UTC)
        result = await session.execute(
            update(Notification)
            .where(
                and_(
                    Notification.created_at < cutoff,
                    Notification.deleted_at.is_(None),
                )
            )
            .values(deleted_at=now)
        )
        return result.rowcount  # type: ignore[return-value]
