"""Budget rollover snapshot invalidation helpers."""

from collections.abc import Iterable
from datetime import date

from src.budget_allocation.periods import get_period_boundaries
from src.interfaces import IUnitOfWork


async def invalidate_carryover_from_period(
    uow: IUnitOfWork,
    category_id: int,
    from_date: date,
    *,
    period_type: str = "monthly",
    anchor: date | None = None,
    interval: int = 1,
) -> None:
    """Delete derived carryover and pool snapshots from the period onward."""
    from_period, _ = get_period_boundaries(from_date, period_type, anchor, interval)
    await uow.carryovers.delete_from_period(category_id, from_period)
    await uow.budget_pool_balances.delete_from_period(from_period)


async def invalidate_carryover_for_categories(
    uow: IUnitOfWork, category_ids: Iterable[int]
) -> None:
    """Delete all carryover snapshots for a category set; clear pool ledger too."""
    unique_ids = sorted(set(category_ids))
    if not unique_ids:
        return
    await uow.carryovers.delete_all_for_categories(unique_ids)
    await uow.budget_pool_balances.delete_all_for_tenant()
