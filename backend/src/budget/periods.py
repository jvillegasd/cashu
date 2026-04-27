"""Budget period boundary calculation utilities."""

from calendar import monthrange
from datetime import date, timedelta

from src.auth.constants import BudgetPeriodType


def _month_diff(a: date, b: date) -> int:
    return (a.year - b.year) * 12 + (a.month - b.month)


def _add_months(d: date, months: int) -> date:
    total = (d.year * 12 + d.month - 1) + months
    y, m = divmod(total, 12)
    return date(y, m + 1, 1)


def get_period_boundaries(
    reference_date: date,
    period_type: str = BudgetPeriodType.MONTHLY,
    anchor: date | None = None,
    interval: int = 1,
) -> tuple[date, date]:
    """Return the inclusive budget period containing ``reference_date``."""
    if interval < 1:
        raise ValueError("interval must be >= 1")

    if period_type == BudgetPeriodType.MONTHLY:
        if interval == 1:
            first = date(reference_date.year, reference_date.month, 1)
            last_day = monthrange(reference_date.year, reference_date.month)[1]
            return first, date(reference_date.year, reference_date.month, last_day)

        anchor_month = (
            date(anchor.year, anchor.month, 1)
            if anchor
            else date(reference_date.year, 1, 1)
        )
        ref_first = date(reference_date.year, reference_date.month, 1)
        months_since = _month_diff(ref_first, anchor_month)
        period_num = months_since // interval
        start = _add_months(anchor_month, period_num * interval)
        end_month = _add_months(anchor_month, (period_num + 1) * interval)
        return start, end_month - timedelta(days=1)

    if anchor is None:
        raise ValueError("anchor is required for 'days' period type")

    days_since = (reference_date - anchor).days
    period_num = days_since // interval
    start = anchor + timedelta(days=period_num * interval)
    return start, start + timedelta(days=interval - 1)


def get_adjacent_period(
    current_start: date,
    direction: int,
    period_type: str = BudgetPeriodType.MONTHLY,
    anchor: date | None = None,
    interval: int = 1,
) -> tuple[date, date]:
    """Return the period before or after ``current_start``."""
    if period_type == BudgetPeriodType.MONTHLY:
        ref = _add_months(current_start, direction * interval)
        return get_period_boundaries(ref, period_type, anchor, interval)

    _, current_end = get_period_boundaries(current_start, period_type, anchor, interval)
    ref = (
        current_end + timedelta(days=1)
        if direction > 0
        else current_start - timedelta(days=1)
    )
    return get_period_boundaries(ref, period_type, anchor, interval)


def list_periods_for_year(
    year: int,
    period_type: str = BudgetPeriodType.MONTHLY,
    anchor: date | None = None,
    interval: int = 1,
) -> list[tuple[date, date]]:
    """Return all budget periods overlapping ``year``."""
    year_end = date(year, 12, 31)
    start, end = get_period_boundaries(date(year, 1, 1), period_type, anchor, interval)
    periods: list[tuple[date, date]] = []
    while start <= year_end:
        periods.append((start, end))
        start, end = get_adjacent_period(start, 1, period_type, anchor, interval)
    return periods
