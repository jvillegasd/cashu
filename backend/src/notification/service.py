"""Notification domain business logic."""

from datetime import UTC, datetime, timedelta
from typing import Optional

from sqlalchemy import and_, update
from src.interfaces import IUnitOfWork
from src.notification.constants import (
    CATEGORY_PREF_MAP,
    NOTIFICATION_ICONS,
)
from src.notification.models import Notification


async def create_notification(
    uow: IUnitOfWork,
    *,
    user_id: int,
    category: str,
    type: str,
    title: str,
    message: Optional[str] = None,
    reference_type: Optional[str] = None,
    reference_id: Optional[int] = None,
    dedup_key: Optional[str] = None,
) -> Optional[Notification]:
    """Create a notification if the user has the category enabled.

    Checks the user_setting for the corresponding notify_* preference.
    Uses dedup_key to prevent duplicate scheduled notifications.
    Returns None if suppressed by preference or deduplication.
    """
    # Check user preference
    pref_column = CATEGORY_PREF_MAP.get(category)
    if pref_column:
        settings = await uow.user_settings.get_by_user_id(user_id)
        if settings and not getattr(settings, pref_column, True):
            return None

    # Deduplication check
    if dedup_key:
        existing = await uow.notifications.find_by_dedup_key(dedup_key)
        if existing:
            return None

    icon, icon_color = NOTIFICATION_ICONS.get(type, ("info", "text-on-surface-variant"))

    return await uow.notifications.create(
        category=category,
        type=type,
        title=title,
        message=message,
        icon=icon,
        icon_color=icon_color,
        reference_type=reference_type,
        reference_id=reference_id,
        dedup_key=dedup_key,
    )


async def bulk_cleanup_notifications(uow: IUnitOfWork, days: int) -> int:
    """Soft-delete all notifications older than N days across all users.

    Uses the UoW session directly since this is a global operation
    not scoped to any tenant or user.
    """
    cutoff = datetime.now(UTC) - timedelta(days=days)
    now = datetime.now(UTC)
    result = await uow.session.execute(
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
