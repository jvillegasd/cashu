from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from src.auth.dependencies import verified_user
from src.auth.schemas import UserOut
from src.dashboard import service
from src.dashboard.dependencies import require_read_dashboard
from src.dashboard.schemas import BreakdownOut, PeriodSummaryOut, UpcomingPaymentOut
from src.dependencies import TenantableUnitOfWorkDependency

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
    dependencies=[require_read_dashboard],
)


def _parse_month(month: Optional[str]) -> date:
    """Parse ``YYYY-MM`` or ``YYYY-MM-DD`` to a date, default to today's first-of-month."""
    if month:
        parts = month.split("-")
        if len(parts) == 3:
            return date(int(parts[0]), int(parts[1]), int(parts[2]))
        return date(int(parts[0]), int(parts[1]), 1)
    today = date.today()
    return today.replace(day=1)


@router.get("/summary", response_model=PeriodSummaryOut)
async def get_summary(
    uow: TenantableUnitOfWorkDependency,
    month: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}(-\d{2})?$"),
    user: UserOut = Depends(verified_user),
) -> PeriodSummaryOut:
    from src.budget_allocation.periods import get_period_boundaries
    from src.budget_allocation.service import get_user_period_config

    primary_currency = await _get_primary_currency(user.id, uow)
    parsed = _parse_month(month)
    period_type, anchor, interval = await get_user_period_config(uow, user.id)
    period_start, period_end = get_period_boundaries(
        parsed, period_type, anchor, interval
    )
    return await service.get_period_summary(
        parsed,
        uow,
        primary_currency=primary_currency,
        period_start=period_start,
        period_end=period_end,
    )


@router.get("/breakdown", response_model=BreakdownOut)
async def get_breakdown(
    uow: TenantableUnitOfWorkDependency,
    month: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}(-\d{2})?$"),
    user: UserOut = Depends(verified_user),
) -> BreakdownOut:
    from src.budget_allocation.periods import get_period_boundaries
    from src.budget_allocation.service import get_user_period_config

    primary_currency = await _get_primary_currency(user.id, uow)
    parsed = _parse_month(month)
    period_type, anchor, interval = await get_user_period_config(uow, user.id)
    period_start, period_end = get_period_boundaries(
        parsed, period_type, anchor, interval
    )
    return await service.get_spending_breakdown(
        parsed,
        uow,
        primary_currency=primary_currency,
        period_start=period_start,
        period_end=period_end,
    )


@router.get("/upcoming", response_model=list[UpcomingPaymentOut])
async def get_upcoming(
    uow: TenantableUnitOfWorkDependency,
) -> list[UpcomingPaymentOut]:
    return await service.get_upcoming_payments(uow)


async def _get_primary_currency(user_id: int, uow) -> str:
    """Read the user's primary currency from settings.

    Uses ``get_or_create_by_user_id`` so users who predate settings-at-
    registration (or who were created via code paths that skipped it)
    transparently get a default row on first read instead of a 500.
    """
    settings = await uow.user_settings.get_or_create_by_user_id(user_id)
    return settings.primary_currency
