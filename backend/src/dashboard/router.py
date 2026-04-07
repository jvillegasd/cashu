from datetime import date
from typing import Optional

from fastapi import APIRouter, Query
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
    """Parse YYYY-MM string to first day of month, default to current month."""
    if month:
        year, m = month.split("-")
        return date(int(year), int(m), 1)
    today = date.today()
    return today.replace(day=1)


@router.get("/summary", response_model=PeriodSummaryOut)
async def get_summary(
    uow: TenantableUnitOfWorkDependency,
    month: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}$"),
) -> PeriodSummaryOut:
    return await service.get_period_summary(_parse_month(month), uow)


@router.get("/breakdown", response_model=BreakdownOut)
async def get_breakdown(
    uow: TenantableUnitOfWorkDependency,
    month: Optional[str] = Query(None, pattern=r"^\d{4}-\d{2}$"),
) -> BreakdownOut:
    return await service.get_spending_breakdown(_parse_month(month), uow)


@router.get("/upcoming", response_model=list[UpcomingPaymentOut])
async def get_upcoming(
    uow: TenantableUnitOfWorkDependency,
) -> list[UpcomingPaymentOut]:
    return await service.get_upcoming_payments(uow)
