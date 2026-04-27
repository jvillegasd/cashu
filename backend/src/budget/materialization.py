"""Budget period and allocation materialization."""

from datetime import date
from decimal import Decimal

from src.budget.carryover import propagate_carryover_forward
from src.budget.constants import BudgetRolloverType
from src.budget.models import Budget, BudgetCategory, BudgetPeriod
from src.budget.periods import get_adjacent_period, get_period_boundaries
from src.interfaces import IUnitOfWork
from src.pagination import PaginationParams

ZERO = Decimal("0")

PAST_PERIODS = 12
FUTURE_PERIODS = 12


def materialization_window(
    today: date,
    budget: Budget,
    *,
    past_periods: int = PAST_PERIODS,
    future_periods: int = FUTURE_PERIODS,
) -> list[tuple[date, date]]:
    """Return the rolling materialization window for ``budget``."""
    start, end = get_period_boundaries(
        today, budget.period_type, budget.period_anchor, budget.period_interval
    )
    periods = [(start, end)]
    cursor_start = start
    for _ in range(past_periods):
        cursor_start, cursor_end = get_adjacent_period(
            cursor_start,
            -1,
            budget.period_type,
            budget.period_anchor,
            budget.period_interval,
        )
        periods.insert(0, (cursor_start, cursor_end))
    cursor_start = start
    for _ in range(future_periods):
        cursor_start, cursor_end = get_adjacent_period(
            cursor_start,
            1,
            budget.period_type,
            budget.period_anchor,
            budget.period_interval,
        )
        periods.append((cursor_start, cursor_end))
    return periods


def materialization_window_right_edge(today: date, budget: Budget) -> date:
    """Return ``period_end`` of the last future period in the rolling window.

    The nightly cron uses this to short-circuit tenants whose stored
    ``last_extended_through`` already covers the right edge."""
    return materialization_window(today, budget)[-1][1]


async def ensure_budget_categories(
    uow: IUnitOfWork, budget: Budget
) -> list[BudgetCategory]:
    """Ensure every non-deleted tenant category has a budget membership."""
    category_result = await uow.categories.find_all(
        pagination=PaginationParams(page=-1)
    )
    existing_ids = {
        item.category_id
        for item in await uow.budget_categories.list_for_budget(
            budget.id, active_only=False
        )
    }
    rows: list[dict[str, object]] = [
        {"budget_id": budget.id, "category_id": category.id, "display_order": idx}
        for idx, category in enumerate(category_result.items)
        if category.id not in existing_ids
    ]
    if rows:
        await uow.budget_categories.bulk_insert_missing(rows)
        all_categories = await uow.budget_categories.list_for_budget(
            budget.id, active_only=False
        )
        periods = await uow.budget_periods.list_for_budget(budget.id)
        new_category_ids = {row["category_id"] for row in rows}
        for budget_category in all_categories:
            if budget_category.category_id in new_category_ids:
                await materialize_allocations_for_category(
                    uow, budget_category, periods
                )
        return all_categories
    return await uow.budget_categories.list_for_budget(budget.id, active_only=False)


async def materialize_allocations_for_category(
    uow: IUnitOfWork,
    budget_category: BudgetCategory,
    periods: list[BudgetPeriod],
) -> None:
    rows: list[dict[str, object]] = []
    carryover_in: Decimal = ZERO
    allocations_by_period = {
        alloc.budget_period_id: alloc
        for alloc in await uow.budget_category_allocations.list_for_budget_category(
            budget_category.id
        )
    }
    for period in periods:
        if period.id in allocations_by_period:
            allocation = allocations_by_period[period.id]
            carryover_in = allocation.available
            continue
        start_id = budget_category.rollover_start_period_id
        applies = (
            budget_category.rollover_type == BudgetRolloverType.ENABLED
            and start_id is not None
            and period.id != start_id
        )
        rows.append(
            {
                "budget_period_id": period.id,
                "budget_category_id": budget_category.id,
                "carryover_in": carryover_in if applies else ZERO,
            }
        )
        carryover_in = ZERO
    await uow.budget_category_allocations.bulk_insert_missing(rows)


async def materialize_period(
    uow: IUnitOfWork,
    budget: Budget,
    period_start: date,
    period_end: date,
) -> BudgetPeriod:
    """Create a period and all missing allocation rows."""
    period = await uow.budget_periods.insert_if_missing(
        budget.id, period_start, period_end
    )
    budget_categories = await ensure_budget_categories(uow, budget)
    existing_bc_ids = {
        alloc.budget_category_id
        for alloc in await uow.budget_category_allocations.list_for_period(period.id)
    }
    previous = await uow.budget_periods.previous_period(budget.id, period_start)
    prev_available_by_bc: dict[int, Decimal] = (
        {
            alloc.budget_category_id: alloc.available
            for alloc in await uow.budget_category_allocations.list_for_period(
                previous.id
            )
        }
        if previous is not None
        else {}
    )
    rows: list[dict[str, object]] = []
    for budget_category in budget_categories:
        if budget_category.id in existing_bc_ids:
            continue
        carryover_in: Decimal = ZERO
        if (
            budget_category.rollover_type == BudgetRolloverType.ENABLED
            and budget_category.rollover_start_period_id is not None
            and previous is not None
        ):
            carryover_in = prev_available_by_bc.get(budget_category.id, ZERO)
        rows.append(
            {
                "budget_period_id": period.id,
                "budget_category_id": budget_category.id,
                "carryover_in": carryover_in,
            }
        )
    await uow.budget_category_allocations.bulk_insert_missing(rows)
    return period


async def get_or_create_period(
    uow: IUnitOfWork, budget: Budget, reference_date: date
) -> BudgetPeriod:
    existing = await uow.budget_periods.find_covering(budget.id, reference_date)
    if existing is not None:
        return existing
    period_start, period_end = get_period_boundaries(
        reference_date, budget.period_type, budget.period_anchor, budget.period_interval
    )
    return await materialize_period(uow, budget, period_start, period_end)


async def materialize_window(uow: IUnitOfWork, budget: Budget, today: date) -> None:
    for period_start, period_end in materialization_window(today, budget):
        if period_start < budget.starts_on:
            continue
        await materialize_period(uow, budget, period_start, period_end)


async def materialize_window_sql(uow: IUnitOfWork, budget: Budget, today: date) -> None:
    """Bulk materialization for the cron path.

    Inserts missing periods one by one (Python — ``generate_series`` doesn't
    fit the ``days`` period type), then bulk-inserts every missing
    ``(period, category)`` allocation via a single SQL statement. The bulk
    insert leaves ``carryover_in`` at its zero default; we then walk
    ``propagate_carryover_forward`` once per rollover-enabled
    ``budget_category`` to stamp the chain. In steady state the SQL is a
    no-op (ON CONFLICT) and the propagation walk early-breaks at the first
    already-correct row, so this stays cheap."""
    for period_start, period_end in materialization_window(today, budget):
        if period_start < budget.starts_on:
            continue
        await uow.budget_periods.insert_if_missing(budget.id, period_start, period_end)
    budget_categories = await ensure_budget_categories(uow, budget)
    await uow.budget_category_allocations.bulk_materialize_window(budget.id)

    rollover_categories = [
        bc for bc in budget_categories if bc.rollover_type == BudgetRolloverType.ENABLED
    ]
    if not rollover_categories:
        return
    periods = await uow.budget_periods.list_for_budget(budget.id)
    if not periods:
        return
    earliest_period_id = periods[0].id
    for budget_category in rollover_categories:
        await propagate_carryover_forward(uow, budget_category.id, earliest_period_id)
