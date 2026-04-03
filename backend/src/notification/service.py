"""Notification domain business logic."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from src.interfaces import IUnitOfWork

if TYPE_CHECKING:
    from src.notification.models import Notification
from src.notification.constants import (
    CATEGORY_PREF_MAP,
    DEFAULT_NOTIFICATION_ICON,
    NOTIFICATION_ICONS,
)
from src.notification.repositories import NotificationRepository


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

    icon, icon_color = NOTIFICATION_ICONS.get(type, DEFAULT_NOTIFICATION_ICON)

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

    Delegates to the repository static method since this is a global
    operation not scoped to any tenant or user.
    """
    return await NotificationRepository.bulk_soft_delete_older_than(uow.session, days)
