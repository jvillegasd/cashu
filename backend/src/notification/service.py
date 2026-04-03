"""Notification domain business logic."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from src.interfaces import IUnitOfWork
from src.notification.constants import (
    CATEGORY_PREF_MAP,
    DEFAULT_NOTIFICATION_ICON,
    LARGE_EXPENSE_THRESHOLD,
    NOTIFICATION_ICONS,
    NotificationCategory,
    NotificationType,
    ReferenceType,
)
from src.notification.repositories import NotificationRepository

if TYPE_CHECKING:
    from src.notification.models import Notification
    from src.transaction.models import Transaction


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


# ---------------------------------------------------------------------------
# Transaction notification strategies
# ---------------------------------------------------------------------------

async def _check_income_received(
    txn: Transaction, user_id: int, uow: IUnitOfWork
) -> None:
    if txn.amount <= 0 or not txn.category:
        return
    is_income = txn.category.treat_as_income or (
        txn.category.category_group
        and txn.category.category_group.treat_as_income
    )
    if not is_income:
        return
    await create_notification(
        uow,
        user_id=user_id,
        category=NotificationCategory.TRANSACTION_EVENT,
        type=NotificationType.INCOME_RECEIVED,
        title=f"Income received — ${abs(txn.amount):,.2f}",
        reference_type=ReferenceType.TRANSACTION,
        reference_id=txn.id,
    )


async def _check_recurrent_fulfilled(
    txn: Transaction, user_id: int, uow: IUnitOfWork
) -> None:
    if not txn.recurrent_id:
        return
    try:
        recurrent = await uow.recurrent_transactions.get_by_id(txn.recurrent_id)
        await create_notification(
            uow,
            user_id=user_id,
            category=NotificationCategory.TRANSACTION_EVENT,
            type=NotificationType.RECURRENT_FULFILLED,
            title=f"{recurrent.merchant} payment fulfilled",
            reference_type=ReferenceType.TRANSACTION,
            reference_id=txn.id,
        )
    except Exception:  # nosec: B110 — notification is best-effort
        pass


async def _check_large_expense(
    txn: Transaction, user_id: int, uow: IUnitOfWork
) -> None:
    if txn.amount >= -LARGE_EXPENSE_THRESHOLD:
        return
    await create_notification(
        uow,
        user_id=user_id,
        category=NotificationCategory.TRANSACTION_EVENT,
        type=NotificationType.LARGE_EXPENSE,
        title=f"Large expense: ${abs(txn.amount):,.2f} at {txn.payee}",
        reference_type=ReferenceType.TRANSACTION,
        reference_id=txn.id,
    )


TRANSACTION_NOTIFICATION_STRATEGIES = [
    _check_income_received,
    _check_recurrent_fulfilled,
    _check_large_expense,
]


async def notify_transaction(txn: Transaction, uow: IUnitOfWork) -> None:
    """Run all transaction notification strategies."""
    user_id: int = uow._user_id  # type: ignore[union-attr]
    for strategy in TRANSACTION_NOTIFICATION_STRATEGIES:
        await strategy(txn, user_id, uow)
