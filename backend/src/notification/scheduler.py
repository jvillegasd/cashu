"""Scheduled notification jobs — run via APScheduler in FastAPI lifespan."""

import logging
from datetime import UTC, date, datetime, timedelta

from src.constants import BRACKET_OPERATORS
from src.notification.constants import (
    NOTIFICATION_RETENTION_DAYS,
    NotificationCategory,
    NotificationType,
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
            pagination=PaginationParams(page=1, page_size=1000)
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
    from sqlalchemy import and_, update

    from src.notification.models import Notification
    from src.unit_of_work import AsyncSessionLocal

    cutoff = datetime.now(UTC) - timedelta(days=NOTIFICATION_RETENTION_DAYS)
    now = datetime.now(UTC)

    try:
        async with AsyncSessionLocal() as session:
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
            await session.commit()
            deleted = result.rowcount
            if deleted:
                logger.info("Cleaned up %d old notifications.", deleted)
    except Exception:
        logger.exception("Error cleaning old notifications.")


async def _check_payment_reminders(uow: "UnitOfWork", user_id: int) -> None:
    """Create notifications for upcoming and overdue payments."""
    today = date.today()
    upcoming_window = today + timedelta(days=3)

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
        pagination=PaginationParams(page=1, page_size=100),
    )

    for rec in recurrents.items:
        if rec.end_date and rec.end_date < today:
            continue

        billing_date = compute_billing_date(rec.anchor_date, rec.cadence, today)
        cycle_start, cycle_end = get_cycle_range(rec.cadence, billing_date)

        # Upcoming: billing date is 1-3 days away
        if today < billing_date <= upcoming_window:
            days_until = (billing_date - today).days
            label = "tomorrow" if days_until == 1 else f"in {days_until} days"
            await create_notification(
                uow,
                user_id=user_id,
                category=NotificationCategory.PAYMENT_REMINDER,
                type=NotificationType.PAYMENT_UPCOMING,
                title=f"{rec.merchant} payment due {label}",
                reference_type="recurrent_transaction",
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
                    reference_type="recurrent_transaction",
                    reference_id=rec.id,
                    dedup_key=f"payment_overdue:{rec.id}:{cycle_start}",
                )


async def _check_budget_alerts(uow: "UnitOfWork", user_id: int) -> None:
    """Create notifications for overspent categories and utilization thresholds."""
    from src.budget_allocation.service import get_budget_summary

    today = date.today()
    month = today.replace(day=1)
    summary = await get_budget_summary(month, uow)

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
                reference_type="budget",
                reference_id=cat.totals.budget_id,
                dedup_key=f"category_overspent:{cat_id}:{month}",
            )
        elif budgeted > 0:
            utilization = activity / budgeted
            if utilization >= 1.0:
                await create_notification(
                    uow,
                    user_id=user_id,
                    category=NotificationCategory.BUDGET_ALERT,
                    type=NotificationType.UTILIZATION_100,
                    title=f"{cat_name} budget fully used",
                    reference_type="budget",
                    reference_id=cat.totals.budget_id,
                    dedup_key=f"utilization_100:{cat_id}:{month}",
                )
            elif utilization >= 0.8:
                await create_notification(
                    uow,
                    user_id=user_id,
                    category=NotificationCategory.BUDGET_ALERT,
                    type=NotificationType.UTILIZATION_80,
                    title=f"{cat_name} budget at {int(utilization * 100)}%",
                    reference_type="budget",
                    reference_id=cat.totals.budget_id,
                    dedup_key=f"utilization_80:{cat_id}:{month}",
                )
