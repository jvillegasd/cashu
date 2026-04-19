"""Budget period boundary calculation utilities.

Two base period types:
  - ``monthly``: Calendar-month–aligned periods spanning ``interval`` months.
    Anchor determines quarter/semester alignment when interval > 1.
  - ``days``: Fixed-length periods of ``interval`` days counted from an anchor date.
"""

from calendar import monthrange
from datetime import date, timedelta

from src.auth.constants import BudgetPeriodType


def _month_diff(a: date, b: date) -> int:
    """Return the signed number of months from *b* to *a* (year-aware)."""
    return (a.year - b.year) * 12 + (a.month - b.month)


def _add_months(d: date, months: int) -> date:
    """Return the 1st of the month that is *months* ahead of *d*."""
    total = (d.year * 12 + d.month - 1) + months
    y, m = divmod(total, 12)
    return date(y, m + 1, 1)


def get_period_boundaries(
    reference_date: date,
    period_type: str = BudgetPeriodType.MONTHLY,
    anchor: date | None = None,
    interval: int = 1,
) -> tuple[date, date]:
    """Return the (start, end) of the period containing *reference_date*.

    Returns ``(period_start, period_end)`` inclusive on both ends.
    """
    if interval < 1:
        raise ValueError("interval must be >= 1")

    # ── Monthly (calendar-aware) ──────────────────────────────────
    if period_type == BudgetPeriodType.MONTHLY:
        if interval == 1:
            first = date(reference_date.year, reference_date.month, 1)
            last_day = monthrange(reference_date.year, reference_date.month)[1]
            return first, date(reference_date.year, reference_date.month, last_day)

        # Multi-month: determine which N-month block the reference falls in.
        # Anchor month decides alignment (default January).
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
        end = end_month - timedelta(days=1)
        return start, end

    # ── Days (fixed-length from anchor) ───────────────────────────
    if anchor is None:
        raise ValueError("anchor is required for 'days' period type")

    period_days = interval
    if period_days <= 0:
        raise ValueError("period_days must be positive (check interval value)")

    days_since = (reference_date - anchor).days
    period_num = days_since // period_days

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
    """Return the period before (*direction* = -1) or after (+1)."""
    if period_type == BudgetPeriodType.MONTHLY:
        ref = _add_months(current_start, direction * interval)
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
