"""Budget period boundary calculation utilities."""

from calendar import monthrange
from datetime import date, timedelta

from src.auth.constants import BudgetPeriodType


def get_period_boundaries(
    reference_date: date,
    period_type: str = BudgetPeriodType.MONTHLY,
    anchor: date | None = None,
    interval: int = 1,
) -> tuple[date, date]:
    """Return the (start, end) of the period containing ``reference_date``.

    Args:
        reference_date: Any date — the function finds which period it belongs to.
        period_type: One of ``BudgetPeriodType`` values.
        anchor: The date from which periods are counted. Required for
            non-monthly types. Ignored for monthly.
        interval: Multiplier for the base unit (weeks or days).

    Returns:
        ``(period_start, period_end)`` inclusive on both ends.
    """
    if period_type == BudgetPeriodType.MONTHLY:
        first = date(reference_date.year, reference_date.month, 1)
        last_day = monthrange(reference_date.year, reference_date.month)[1]
        return first, date(reference_date.year, reference_date.month, last_day)

    if anchor is None:
        raise ValueError("anchor is required for non-monthly period types")

    if period_type == BudgetPeriodType.WEEKLY:
        period_days = 7 * interval
    elif period_type == BudgetPeriodType.BIWEEKLY:
        period_days = 14
    elif period_type == BudgetPeriodType.CUSTOM_DAYS:
        period_days = interval
    else:
        raise ValueError(f"Unknown period type: {period_type}")

    if period_days <= 0:
        raise ValueError("period_days must be positive (check interval value)")

    days_since = (reference_date - anchor).days
    if days_since >= 0:
        period_num = days_since // period_days
    else:
        period_num = -(-days_since // period_days) - 1

    start = anchor + timedelta(days=period_num * period_days)
    end = start + timedelta(days=period_days - 1)
    return start, end


def get_adjacent_period(
    current_start: date,
    direction: int,
    period_type: str = BudgetPeriodType.MONTHLY,
    anchor: date | None = None,
    interval: int = 1,
) -> tuple[date, date]:
    """Return the period before (direction=-1) or after (direction=+1).

    Args:
        current_start: The start of the current period.
        direction: -1 for previous, +1 for next.
        period_type: Period type setting.
        anchor: Anchor date for non-monthly types.
        interval: Interval multiplier.

    Returns:
        ``(period_start, period_end)`` of the adjacent period.
    """
    if period_type == BudgetPeriodType.MONTHLY:
        if direction > 0:
            # Next month
            if current_start.month == 12:
                ref = date(current_start.year + 1, 1, 1)
            else:
                ref = date(current_start.year, current_start.month + 1, 1)
        else:
            # Previous month
            if current_start.month == 1:
                ref = date(current_start.year - 1, 12, 1)
            else:
                ref = date(current_start.year, current_start.month - 1, 1)
        return get_period_boundaries(ref, period_type, anchor, interval)

    _, current_end = get_period_boundaries(current_start, period_type, anchor, interval)
    if direction > 0:
        ref = current_end + timedelta(days=1)
    else:
        ref = current_start - timedelta(days=1)
    return get_period_boundaries(ref, period_type, anchor, interval)


def list_periods_for_year(
    year: int,
    period_type: str = BudgetPeriodType.MONTHLY,
    anchor: date | None = None,
    interval: int = 1,
) -> list[tuple[date, date]]:
    """Return all period boundaries that overlap with a given year."""
    year_start = date(year, 1, 1)
    year_end = date(year, 12, 31)

    periods: list[tuple[date, date]] = []
    start, end = get_period_boundaries(year_start, period_type, anchor, interval)

    while start <= year_end:
        periods.append((start, end))
        start, end = get_adjacent_period(start, 1, period_type, anchor, interval)

    return periods
