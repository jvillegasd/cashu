from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Optional

from sqlalchemy import and_, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from src.constants import BRACKET_OPERATORS
from src.notification.models import Notification
from src.schemas import QueryFilter
from src.tenant.repositories import TenantableRepository

if TYPE_CHECKING:
    from src.audit.context import AuditContext


class NotificationRepository(TenantableRepository[Notification]):
    """Notification repository scoped by tenant_id and user_id."""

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
        # Route the delete through ``BaseRepository.hard_delete_by_id`` so the
        # auto-audit hook fires with a full ``before`` snapshot. The
        # tenant-aware ``get_by_id`` only filters by tenant; ``find_one``
        # below adds the user_id constraint that the original raw DELETE
        # provided, so we never delete a notification belonging to a
        # different user inside the same tenant.
        notification = await self.find_one(
            [
                QueryFilter(
                    field_name="id",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=notification_id,
                ),
                QueryFilter(
                    field_name="user_id",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=self._user_id,
                ),
            ],
            include_deleted=True,
        )
        if notification is None:
            return
        await super().hard_delete_by_id(notification.id)

    async def hard_delete_all(self) -> int:
        # Route through ``bulk_hard_delete`` so each removed notification
        # gets a generic DELETE audit row with its full ``before`` snapshot.
        # ``TenantableRepository.bulk_hard_delete`` prepends the tenant
        # filter automatically, so the user_id filter here narrows the set
        # to *this* user inside the current tenant.
        return await self.bulk_hard_delete(
            [
                QueryFilter(
                    field_name="user_id",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=self._user_id,
                ),
            ]
        )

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
