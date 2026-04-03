"""Scheduled notification jobs — run via APScheduler in FastAPI lifespan."""

import logging
from datetime import date, timedelta

from src.constants import BRACKET_OPERATORS
from src.notification.constants import (
    DEFAULT_BUDGET_ALERT_CRITICAL_PCT,
    DEFAULT_BUDGET_ALERT_WARNING_PCT,
    NOTIFICATION_RETENTION_DAYS,
    PAYMENT_REMINDER_DAYS_AHEAD,
    SCHEDULER_RECURRENT_BATCH_SIZE,
    SCHEDULER_USER_BATCH_SIZE,
    TOMORROW_THRESHOLD,
    NotificationCategory,
    NotificationType,
    ReferenceType,
)
from src.notification.service import create_notification
from src.pagination import PaginationParams
from src.recurrent.service import compute_billing_date, get_cycle_range
from src.schemas import QueryFilter
from src.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


async def run_daily_notification_checks() -> None:
    """Iterate all users, check payment reminders and budget alerts."""
    async with UnitOfWork() as uow:
        users = await uow.auth_users.find_all(
            pagination=PaginationParams(page=1, page_size=SCHEDULER_USER_BATCH_SIZE)
        )

    for user in users.items:
        try:
            async with UnitOfWork(tenant_id=user.tenant_id, user_id=user.id) as uow:
                await _check_payment_reminders(uow, user.id)
                await _check_budget_alerts(uow, user.id)
        except Exception:
            logger.exception("Error running notification checks for user %s", user.id)


async def run_notification_cleanup() -> None:
    """Soft-delete notifications older than retention period in a single query."""
    from src.notification.service import bulk_cleanup_notifications

    try:
        async with UnitOfWork() as uow:
            deleted = await bulk_cleanup_notifications(uow, NOTIFICATION_RETENTION_DAYS)
            if deleted:
                logger.info("Cleaned up %d old notifications.", deleted)
    except Exception:
        logger.exception("Error cleaning old notifications.")


async def _check_payment_reminders(uow: "UnitOfWork", user_id: int) -> None:
    """Create notifications for upcoming and overdue payments."""
    today = date.today()
    upcoming_window = today + timedelta(days=PAYMENT_REMINDER_DAYS_AHEAD)

    filters = [
        QueryFilter(
            field_name="status",
            operation=BRACKET_OPERATORS["[eq]"],
            value="active",
        ),
    ]
    recurrents = await uow.recurrent_transactions.find_all(
        filters=filters,
        sort_by="anchor_date",
        pagination=PaginationParams(page=1, page_size=SCHEDULER_RECURRENT_BATCH_SIZE),
    )

    for rec in recurrents.items:
        if rec.end_date and rec.end_date < today:
            continue

        billing_date = compute_billing_date(rec.anchor_date, rec.cadence, today)
        cycle_start, cycle_end = get_cycle_range(rec.cadence, billing_date)

        # Upcoming: billing date is 1-3 days away
        if today < billing_date <= upcoming_window:
            days_until = (billing_date - today).days
            label = (
                "tomorrow"
                if days_until == TOMORROW_THRESHOLD
                else f"in {days_until} days"
            )
            await create_notification(
                uow,
                user_id=user_id,
                category=NotificationCategory.PAYMENT_REMINDER,
                type=NotificationType.PAYMENT_UPCOMING,
                title=f"{rec.merchant} payment due {label}",
                reference_type=ReferenceType.RECURRENT_TRANSACTION,
                reference_id=rec.id,
                dedup_key=f"payment_upcoming:{rec.id}:{billing_date}",
            )

        # Overdue: billing date passed, check if paid this cycle
        if billing_date < today:
            payment = await uow.recurrent_payments.find_one_by_cycle(
                rec.id, cycle_start
            )
            if not payment:
                await create_notification(
                    uow,
                    user_id=user_id,
                    category=NotificationCategory.PAYMENT_REMINDER,
                    type=NotificationType.PAYMENT_OVERDUE,
                    title=f"{rec.merchant} payment is overdue",
                    reference_type=ReferenceType.RECURRENT_TRANSACTION,
                    reference_id=rec.id,
                    dedup_key=f"payment_overdue:{rec.id}:{cycle_start}",
                )


async def _check_budget_alerts(uow: "UnitOfWork", user_id: int) -> None:
    """Create notifications for overspent categories and utilization thresholds."""
    from src.budget_allocation.service import get_budget_summary

    today = date.today()
    month = today.replace(day=1)
    summary = await get_budget_summary(month, uow)

    settings = await uow.user_settings.get_by_user_id(user_id)
    warning_pct = (
        settings.budget_alert_threshold_warning
        if settings
        else DEFAULT_BUDGET_ALERT_WARNING_PCT
    ) / 100
    critical_pct = (
        settings.budget_alert_threshold_critical
        if settings
        else DEFAULT_BUDGET_ALERT_CRITICAL_PCT
    ) / 100

    for cat in summary.categories:
        budgeted = cat.totals.budgeted
        activity = abs(cat.totals.activity)
        available = cat.totals.available
        cat_id = cat.category.id
        cat_name = cat.category.name

        if cat.category.is_income:
            continue

        # Overspent
        if available < 0 and budgeted > 0:
            await create_notification(
                uow,
                user_id=user_id,
                category=NotificationCategory.BUDGET_ALERT,
                type=NotificationType.CATEGORY_OVERSPENT,
                title=f"{cat_name} overspent by ${abs(available):,.2f}",
                reference_type=ReferenceType.BUDGET,
                reference_id=cat.totals.budget_id,
                dedup_key=f"category_overspent:{cat_id}:{month}",
            )
        elif budgeted > 0:
            utilization = activity / budgeted
            if utilization >= critical_pct:
                await create_notification(
                    uow,
                    user_id=user_id,
                    category=NotificationCategory.BUDGET_ALERT,
                    type=NotificationType.UTILIZATION_CRITICAL,
                    title=f"{cat_name} budget fully used",
                    reference_type=ReferenceType.BUDGET,
                    reference_id=cat.totals.budget_id,
                    dedup_key=f"utilization_critical:{cat_id}:{month}",
                )
            elif utilization >= warning_pct:
                await create_notification(
                    uow,
                    user_id=user_id,
                    category=NotificationCategory.BUDGET_ALERT,
                    type=NotificationType.UTILIZATION_WARNING,
                    title=f"{cat_name} budget at {int(utilization * 100)}%",
                    reference_type=ReferenceType.BUDGET,
                    reference_id=cat.totals.budget_id,
                    dedup_key=f"utilization_warning:{cat_id}:{month}",
                )
