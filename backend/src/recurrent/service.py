"""Recurrent transaction domain business logic."""

from datetime import date, timedelta

from src.constants import BRACKET_OPERATORS
from src.pagination import PaginationParams
from src.schemas import QueryFilter
from src.unit_of_work import IUnitOfWork

eq = BRACKET_OPERATORS["[eq]"]
ge = BRACKET_OPERATORS["[ge]"]
le = BRACKET_OPERATORS["[le]"]
is_not_null = BRACKET_OPERATORS["[is_not_null]"]


def get_cycle_range(cadence: str, ref_date: date) -> tuple[date, date]:
    """Return (start, end) of the billing cycle containing ref_date."""
    if cadence == "weekly":
        start = ref_date - timedelta(days=ref_date.weekday())  # Monday
        return start, start + timedelta(days=6)
    if cadence == "quarterly":
        q_month = ((ref_date.month - 1) // 3) * 3 + 1
        start = ref_date.replace(month=q_month, day=1)
        if q_month + 3 > 12:
            end = ref_date.replace(year=ref_date.year + 1, month=1, day=1) - timedelta(
                days=1
            )
        else:
            end = ref_date.replace(month=q_month + 3, day=1) - timedelta(days=1)
        return start, end
    if cadence == "yearly":
        return ref_date.replace(month=1, day=1), ref_date.replace(month=12, day=31)
    # monthly (default)
    start = ref_date.replace(day=1)
    if ref_date.month == 12:
        end = ref_date.replace(year=ref_date.year + 1, month=1, day=1) - timedelta(
            days=1
        )
    else:
        end = ref_date.replace(month=ref_date.month + 1, day=1) - timedelta(days=1)
    return start, end


async def get_linked_transaction_map(
    recurrent_items: list,
    ref_date: date,
    uow: IUnitOfWork,
) -> dict[int, int]:
    """Return {recurrent_id: transaction_id} for items linked this cycle.

    For monthly items the cycle is the month of ref_date.  For other cadences
    the appropriate range is computed per item.
    """
    if not recurrent_items:
        return {}

    # Optimisation: fetch all linked transactions for the month in one query.
    # This covers monthly items exactly and gives a superset for others.
    month_start, month_end = get_cycle_range("monthly", ref_date)

    txn_result = await uow.transactions.find_all(
        filters=[
            QueryFilter(field_name="recurrent_id", operation=is_not_null, value=None),
            QueryFilter(field_name="date", operation=ge, value=month_start),
            QueryFilter(field_name="date", operation=le, value=month_end),
        ],
        pagination=PaginationParams(page=-1),
    )

    # Index by recurrent_id → list of (transaction_id, transaction_date)
    txn_by_recurrent: dict[int, list[tuple[int, date]]] = {}
    for t in txn_result.items:
        if t.recurrent_id:
            txn_by_recurrent.setdefault(t.recurrent_id, []).append((t.id, t.date))

    linked: dict[int, int] = {}
    for r in recurrent_items:
        candidates = txn_by_recurrent.get(r.id, [])
        if not candidates:
            continue

        cycle_start, cycle_end = get_cycle_range(r.cadence, ref_date)

        for txn_id, txn_date in candidates:
            if cycle_start <= txn_date <= cycle_end:
                linked[r.id] = txn_id
                break

    return linked


def advance_billing_date(current: date, cadence: str) -> date:
    """Advance a billing date by one cadence cycle."""
    if cadence == "weekly":
        return current + timedelta(days=7)
    if cadence == "quarterly":
        month = current.month + 3
        year = current.year
        if month > 12:
            month -= 12
            year += 1
        day = min(current.day, _last_day_of_month(year, month))
        return current.replace(year=year, month=month, day=day)
    if cadence == "yearly":
        day = min(current.day, _last_day_of_month(current.year + 1, current.month))
        return current.replace(year=current.year + 1, day=day)
    # monthly
    month = current.month + 1
    year = current.year
    if month > 12:
        month = 1
        year += 1
    day = min(current.day, _last_day_of_month(year, month))
    return current.replace(year=year, month=month, day=day)


def rollback_billing_date(current: date, cadence: str) -> date:
    """Roll back a billing date by one cadence cycle."""
    if cadence == "weekly":
        return current - timedelta(days=7)
    if cadence == "quarterly":
        month = current.month - 3
        year = current.year
        if month < 1:
            month += 12
            year -= 1
        day = min(current.day, _last_day_of_month(year, month))
        return current.replace(year=year, month=month, day=day)
    if cadence == "yearly":
        day = min(current.day, _last_day_of_month(current.year - 1, current.month))
        return current.replace(year=current.year - 1, day=day)
    # monthly
    month = current.month - 1
    year = current.year
    if month < 1:
        month = 12
        year -= 1
    day = min(current.day, _last_day_of_month(year, month))
    return current.replace(year=year, month=month, day=day)


def _last_day_of_month(year: int, month: int) -> int:
    if month == 12:
        return 31
    return (date(year, month + 1, 1) - timedelta(days=1)).day


async def sync_billing_date_on_link(
    recurrent_id: int, uow: IUnitOfWork
) -> None:
    """Advance the recurrent item's next_billing_date after linking."""
    recurrent = await uow.recurrent_transactions.get_by_id(recurrent_id)
    new_date = advance_billing_date(recurrent.next_billing_date, recurrent.cadence)
    await uow.recurrent_transactions.update_by_id(
        recurrent_id, next_billing_date=new_date
    )


async def sync_billing_date_on_unlink(
    recurrent_id: int, uow: IUnitOfWork
) -> None:
    """Roll back the recurrent item's next_billing_date after unlinking."""
    recurrent = await uow.recurrent_transactions.get_by_id(recurrent_id)
    new_date = rollback_billing_date(recurrent.next_billing_date, recurrent.cadence)
    await uow.recurrent_transactions.update_by_id(
        recurrent_id, next_billing_date=new_date
    )
