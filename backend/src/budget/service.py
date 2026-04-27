"""Budget domain business logic."""

from datetime import date
from decimal import Decimal
from typing import Any, Iterable, List, NamedTuple

from src.auth.constants import BudgetPeriodType
from src.budget.carryover import propagate_carryover_forward
from src.budget.constants import (
    DEFAULT_BUDGET_NAME,
    DEFAULT_PRIMARY_CURRENCY,
    BudgetBaseIncomeMode,
    BudgetRolloverType,
)
from src.budget.exceptions import (
    BudgetCategoryNotFound,
    MoveBudgetIncomeCategory,
    MoveBudgetInsufficientFunds,
    MoveBudgetSameCategory,
)
from src.budget.materialization import (
    ensure_budget_categories,
    get_or_create_period,
    materialize_allocations_for_category,
    materialize_period,
    materialize_window,
)
from src.budget.models import Budget, BudgetCategoryAllocation
from src.budget.periods import get_adjacent_period, get_period_boundaries
from src.budget.schemas import (
    BudgetCategoryCreateIn,
    BudgetCategoryUpdateIn,
    BudgetCopyIn,
    BudgetOut,
    BudgetSettingsUpdateIn,
    BudgetSuggestionsOut,
    BudgetSummaryCategory,
    BudgetSummaryCategoryInfo,
    BudgetSummaryCategoryTotals,
    BudgetSummaryOut,
    BudgetSummaryTotals,
)
from src.exceptions import NotFound
from src.interfaces import IUnitOfWork


async def get_budget_settings(uow: IUnitOfWork, user_id: int | None = None) -> Budget:
    """Return the tenant's singleton budget, bootstrapping it if absent."""
    existing = await uow.budgets.get_active()
    if existing is not None:
        return existing

    primary_currency = DEFAULT_PRIMARY_CURRENCY
    budget_name = DEFAULT_BUDGET_NAME
    if user_id is not None:
        settings = await uow.user_settings.get_or_create_by_user_id(user_id)
        primary_currency = settings.primary_currency
        budget_name = settings.budget_name

    today = date.today()
    starts_on, _ = get_period_boundaries(today)
    return await uow.budgets.create(
        name=budget_name,
        period_type=BudgetPeriodType.MONTHLY.value,
        period_interval=1,
        base_income_mode=BudgetBaseIncomeMode.EXPECTED.value,
        starts_on=starts_on,
        primary_currency=primary_currency,
    )


class PeriodConfig(NamedTuple):
    period_type: str
    anchor: date | None
    interval: int


async def get_tenant_period_config(uow: IUnitOfWork) -> PeriodConfig:
    budget = await get_budget_settings(uow)
    return PeriodConfig(
        period_type=budget.period_type,
        anchor=budget.period_anchor,
        interval=budget.period_interval,
    )


async def update_budget_settings(
    data: BudgetSettingsUpdateIn,
    uow: IUnitOfWork,
    user_id: int | None = None,
) -> Budget:
    budget = await get_budget_settings(uow, user_id)
    before_grid = (budget.period_type, budget.period_anchor, budget.period_interval)
    update_data = data.model_dump(exclude_unset=True)
    if update_data:
        budget = await uow.budgets.update_by_id(budget.id, **update_data)
    after_grid = (budget.period_type, budget.period_anchor, budget.period_interval)
    if before_grid != after_grid:
        await uow.budget_periods.delete_future_empty(budget.id, date.today())
        await materialize_window(uow, budget, date.today())
        # The window is now sized for the new grid; clear the marker so the
        # nightly cron re-stamps it (and re-runs materialize_window if the
        # new right edge is further out than the old one).
        budget.last_extended_through = None
        await uow.session.flush()
    return budget


async def ensure_period_for_month(
    month: date, uow: IUnitOfWork, user_id: int | None = None
):
    budget = await get_budget_settings(uow, user_id)
    await ensure_budget_categories(uow, budget)
    period = await get_or_create_period(uow, budget, month)
    return budget, period


def _is_income_category(category: Any) -> bool:
    if category.treat_as_income:
        return True
    group = getattr(category, "category_group", None)
    return bool(group and group.treat_as_income)


def _is_visible_category(category: Any) -> bool:
    if category.hidden:
        return False
    group = getattr(category, "category_group", None)
    return not bool(group and group.hidden)


def _to_budget_out(allocation: BudgetCategoryAllocation) -> BudgetOut:
    return BudgetOut(
        id=allocation.id,
        month=allocation.budget_period.period_start,
        budgeted=float(allocation.budgeted),
        activity=float(allocation.activity),
        category_id=allocation.budget_category.category_id,
        created_at=allocation.created_at,
        updated_at=allocation.updated_at,
    )


async def list_budget_allocations(
    month: date,
    uow: IUnitOfWork,
    user_id: int | None = None,
) -> list[BudgetOut]:
    _, period = await ensure_period_for_month(month, uow, user_id)
    allocations = await uow.budget_category_allocations.list_for_period(period.id)
    return [_to_budget_out(allocation) for allocation in allocations]


async def upsert_budget(
    month: date,
    category_id: int,
    budgeted: Decimal,
    uow: IUnitOfWork,
    user_id: int | None = None,
) -> tuple[BudgetCategoryAllocation, bool]:
    budget, period = await ensure_period_for_month(month, uow, user_id)
    budget_category = await uow.budget_categories.find_by_budget_and_category(
        budget.id, category_id
    )
    if budget_category is None:
        budget_category = await uow.budget_categories.create(
            budget_id=budget.id,
            category_id=category_id,
        )
        periods = await uow.budget_periods.list_for_budget(budget.id)
        await materialize_allocations_for_category(uow, budget_category, periods)
    allocation = await uow.budget_category_allocations.find_for_period_and_category(
        period.id, budget_category.id
    )
    created = allocation is None
    if allocation is None:
        await materialize_period(uow, budget, period.period_start, period.period_end)
        allocation = await uow.budget_category_allocations.find_for_period_and_category(
            period.id, budget_category.id
        )
    if allocation is None:
        raise NotFound()
    allocation.budgeted = budgeted
    await uow.session.flush()
    await uow.session.refresh(allocation)
    await propagate_carryover_forward(uow, budget_category.id, period.id)
    return allocation, created


async def update_budget_by_id(
    allocation_id: int,
    budgeted: Decimal | None,
    uow: IUnitOfWork,
) -> BudgetCategoryAllocation:
    allocation = await uow.budget_category_allocations.get_by_id(allocation_id)
    if budgeted is None:
        return allocation
    allocation.budgeted = budgeted
    await uow.session.flush()
    await uow.session.refresh(allocation)
    await propagate_carryover_forward(
        uow, allocation.budget_category_id, allocation.budget_period_id
    )
    return allocation


async def delete_budget_by_id(
    allocation_id: int,
    uow: IUnitOfWork,
) -> BudgetCategoryAllocation:
    allocation = await uow.budget_category_allocations.get_by_id(allocation_id)
    allocation.budgeted = Decimal("0")
    await uow.session.flush()
    await uow.session.refresh(allocation)
    await propagate_carryover_forward(
        uow, allocation.budget_category_id, allocation.budget_period_id
    )
    return allocation


async def clear_budgets_for_period(
    month: date,
    uow: IUnitOfWork,
    user_id: int | None = None,
) -> int:
    _, period = await ensure_period_for_month(month, uow, user_id)
    allocations = await uow.budget_category_allocations.list_for_period(period.id)
    zero = Decimal("0")
    changed = 0
    for allocation in allocations:
        if allocation.budgeted != zero:
            allocation.budgeted = zero
            changed += 1
            await propagate_carryover_forward(
                uow, allocation.budget_category_id, allocation.budget_period_id
            )
    await uow.session.flush()
    return changed


async def copy_budget(
    data: BudgetCopyIn,
    uow: IUnitOfWork,
    user_id: int | None = None,
) -> List[BudgetOut]:
    budget, source_period = await ensure_period_for_month(
        data.source_month, uow, user_id
    )
    target_period = await get_or_create_period(uow, budget, data.target_month)
    source = await uow.budget_category_allocations.list_for_period(source_period.id)
    target_by_category = {
        allocation.budget_category_id: allocation
        for allocation in await uow.budget_category_allocations.list_for_period(
            target_period.id
        )
    }
    zero = Decimal("0")
    for source_allocation in source:
        target = target_by_category.get(source_allocation.budget_category_id)
        if target is None:
            continue
        if data.overwrite or target.budgeted == zero:
            target.budgeted = source_allocation.budgeted
            await uow.session.flush()
            await uow.session.refresh(target)
            await propagate_carryover_forward(
                uow, target.budget_category_id, target.budget_period_id
            )
    return await list_budget_allocations(data.target_month, uow, user_id)


async def move_budget(
    month: date,
    from_category_id: int,
    to_category_id: int,
    amount: Decimal,
    uow: IUnitOfWork,
    user_id: int | None = None,
) -> tuple[Decimal, Decimal]:
    if from_category_id == to_category_id:
        raise MoveBudgetSameCategory()

    await uow.toctou_lock(f"move_budget:{from_category_id}:{to_category_id}:{month}")
    budget, period = await ensure_period_for_month(month, uow, user_id)
    from_bc = await uow.budget_categories.find_by_budget_and_category(
        budget.id, from_category_id
    )
    to_bc = await uow.budget_categories.find_by_budget_and_category(
        budget.id, to_category_id
    )
    if from_bc is None or to_bc is None:
        raise BudgetCategoryNotFound()
    if _is_income_category(from_bc.category) or _is_income_category(to_bc.category):
        raise MoveBudgetIncomeCategory()
    from_alloc = await uow.budget_category_allocations.find_for_period_and_category(
        period.id, from_bc.id, for_update=True
    )
    to_alloc = await uow.budget_category_allocations.find_for_period_and_category(
        period.id, to_bc.id, for_update=True
    )
    if from_alloc is None or to_alloc is None:
        raise NotFound()
    if amount > from_alloc.available:
        raise MoveBudgetInsufficientFunds(
            available=from_alloc.available, requested=amount
        )
    from_alloc.budgeted = from_alloc.budgeted - amount
    to_alloc.budgeted = to_alloc.budgeted + amount
    await uow.session.flush()
    await uow.session.refresh(from_alloc)
    await uow.session.refresh(to_alloc)
    await propagate_carryover_forward(uow, from_bc.id, period.id)
    await propagate_carryover_forward(uow, to_bc.id, period.id)
    return from_alloc.budgeted, to_alloc.budgeted


async def get_budget_summary(
    month: date,
    uow: IUnitOfWork,
    primary_currency: str = "USD",
    *,
    period_start: date | None = None,
    period_end: date | None = None,
    period_type: str = "monthly",
    anchor: date | None = None,
    interval: int = 1,
) -> BudgetSummaryOut:
    budget, period = await ensure_period_for_month(month, uow)
    allocations = await uow.budget_category_allocations.list_for_period(period.id)
    categories: list[BudgetSummaryCategory] = []
    inflow_totals = BudgetSummaryTotals()
    outflow_totals = BudgetSummaryTotals()
    general_pool_carryover = 0.0

    for allocation in allocations:
        budget_category = allocation.budget_category
        category = budget_category.category
        if not budget_category.is_active or not _is_visible_category(category):
            continue
        is_income = _is_income_category(category)
        carryover = float(allocation.carryover_in)
        budgeted = float(allocation.budgeted)
        recurring_activity = float(allocation.recurring_activity)
        other_activity = float(allocation.other_activity)
        activity = float(allocation.activity)
        available = float(allocation.available)

        if is_income:
            general_pool_carryover += max(0.0, available)

        group = category.category_group
        item = BudgetSummaryCategory(
            category=BudgetSummaryCategoryInfo(
                id=category.id,
                name=category.name,
                group_id=group.id if group else None,
                group_name=group.name if group else None,
                is_income=is_income,
            ),
            totals=BudgetSummaryCategoryTotals(
                budget_id=allocation.id,
                budgeted=budgeted,
                activity=activity,
                available=available,
                carryover=carryover,
                recurring_activity=recurring_activity,
                other_activity=other_activity,
            ),
        )
        categories.append(item)
        totals = inflow_totals if is_income else outflow_totals
        totals.budgeted += budgeted
        totals.activity += activity
        totals.available += available
        totals.carryover += carryover
        totals.recurring_activity += recurring_activity
        totals.other_activity += other_activity

    return BudgetSummaryOut(
        month=month,
        period_start=period.period_start,
        period_end=period.period_end,
        totals={"inflow": inflow_totals, "outflow": outflow_totals},
        categories=categories,
        general_pool_carryover=general_pool_carryover,
    )


async def get_budget_suggestions(
    month: date,
    category_id: int,
    uow: IUnitOfWork,
    primary_currency: str = "USD",
    *,
    period_start: date | None = None,
    period_end: date | None = None,
    period_type: str = "monthly",
    anchor: date | None = None,
    interval: int = 1,
    base_income: str = "expected",
) -> BudgetSuggestionsOut:
    budget, period = await ensure_period_for_month(month, uow)
    budget_category = await uow.budget_categories.find_by_budget_and_category(
        budget.id, category_id
    )
    if budget_category is None:
        raise NotFound()

    prev_start, _ = get_adjacent_period(
        period.period_start,
        -1,
        budget.period_type,
        budget.period_anchor,
        budget.period_interval,
    )
    prev_period = await uow.budget_periods.find_by_start(budget.id, prev_start)
    prev_budgeted: float | None = None
    prev_activity: float | None = None
    if prev_period is not None:
        prev_alloc = await uow.budget_category_allocations.find_for_period_and_category(
            prev_period.id, budget_category.id
        )
        if prev_alloc is not None:
            prev_budgeted = float(prev_alloc.budgeted)
            prev_activity = abs(float(prev_alloc.activity))

    activity_values: list[float] = []
    cursor = prev_start
    for _ in range(3):
        cursor_period = await uow.budget_periods.find_by_start(budget.id, cursor)
        if cursor_period is not None:
            allocation = (
                await uow.budget_category_allocations.find_for_period_and_category(
                    cursor_period.id, budget_category.id
                )
            )
            if allocation is not None:
                activity_values.append(abs(float(allocation.activity)))
        cursor, _ = get_adjacent_period(
            cursor, -1, budget.period_type, budget.period_anchor, budget.period_interval
        )

    current = await uow.budget_category_allocations.find_for_period_and_category(
        period.id, budget_category.id
    )
    recurring_total = abs(float(current.recurring_activity)) if current else None
    average_activity_3m = (
        round(sum(activity_values) / len(activity_values), 2)
        if activity_values
        else None
    )

    summary = await get_budget_summary(month, uow)
    inflow = summary.totals.get("inflow", BudgetSummaryTotals())
    mode = budget.base_income_mode or base_income
    if mode == BudgetBaseIncomeMode.CURRENT:
        inflow_available = inflow.activity
    elif mode == BudgetBaseIncomeMode.LARGER:
        inflow_available = max(inflow.budgeted, inflow.activity)
    else:
        inflow_available = inflow.budgeted
    outflow_budgeted = summary.totals.get("outflow", BudgetSummaryTotals()).budgeted

    return BudgetSuggestionsOut(
        previous_budgeted=prev_budgeted,
        previous_activity=prev_activity,
        average_activity_3m=average_activity_3m,
        recurring_total=recurring_total,
        left_to_budget=inflow_available
        + summary.general_pool_carryover
        - outflow_budgeted,
    )


async def list_budget_categories(uow: IUnitOfWork, user_id: int | None = None):
    budget = await get_budget_settings(uow, user_id)
    return await uow.budget_categories.list_for_budget(budget.id, active_only=False)


async def create_budget_category(
    data: BudgetCategoryCreateIn, uow: IUnitOfWork, user_id: int | None = None
):
    budget = await get_budget_settings(uow, user_id)
    start_period_id = None
    if data.rollover_start_period is not None:
        start_period = await get_or_create_period(
            uow, budget, data.rollover_start_period
        )
        start_period_id = start_period.id
    existing = await uow.budget_categories.find_by_budget_and_category(
        budget.id, data.category_id
    )
    if existing is not None:
        return await uow.budget_categories.update_by_id(
            existing.id,
            rollover_type=data.rollover_type,
            rollover_start_period_id=start_period_id,
            display_order=data.display_order,
            is_active=data.is_active,
        )
    budget_category = await uow.budget_categories.create(
        budget_id=budget.id,
        category_id=data.category_id,
        rollover_type=data.rollover_type,
        rollover_start_period_id=start_period_id,
        display_order=data.display_order,
        is_active=data.is_active,
    )
    periods = await uow.budget_periods.list_for_budget(budget.id)
    await materialize_allocations_for_category(uow, budget_category, periods)
    return budget_category


async def update_budget_category(
    budget_category_id: int,
    data: BudgetCategoryUpdateIn,
    uow: IUnitOfWork,
    user_id: int | None = None,
):
    update_data = data.model_dump(exclude_unset=True, exclude={"rollover_start_period"})
    if data.rollover_start_period is not None:
        budget = await get_budget_settings(uow, user_id)
        period = await get_or_create_period(uow, budget, data.rollover_start_period)
        update_data["rollover_start_period_id"] = period.id
    if update_data.get("rollover_type") == BudgetRolloverType.NONE:
        update_data["rollover_start_period_id"] = None
    budget_category = await uow.budget_categories.update_by_id(
        budget_category_id, **update_data
    )
    allocations = await uow.budget_category_allocations.list_for_budget_category(
        budget_category.id
    )
    if allocations:
        await propagate_carryover_forward(
            uow, budget_category.id, allocations[0].budget_period_id
        )
    return budget_category


async def delete_budget_category(budget_category_id: int, uow: IUnitOfWork):
    budget_category = await uow.budget_categories.get_by_id(budget_category_id)
    budget_category.is_active = False
    budget_category.soft_delete()
    await uow.session.flush()
    return budget_category


async def invalidate_carryover_for_categories(
    uow: IUnitOfWork, category_ids: Iterable[int]
) -> None:
    """Compatibility hook for category updates under the new stored model."""
    budget = await uow.budgets.get_active()
    if budget is None:
        return
    for budget_category in await uow.budget_categories.list_by_category_ids(
        budget.id, sorted(set(category_ids))
    ):
        allocations = await uow.budget_category_allocations.list_for_budget_category(
            budget_category.id
        )
        if allocations:
            await propagate_carryover_forward(
                uow, budget_category.id, allocations[0].budget_period_id
            )


async def reconcile_period(
    period_start: date,
    uow: IUnitOfWork,
) -> BudgetSummaryOut:
    budget = await get_budget_settings(uow)
    period = await uow.budget_periods.find_by_start(budget.id, period_start)
    if period is None:
        period = await get_or_create_period(uow, budget, period_start)
    allocations = await uow.budget_category_allocations.list_for_period(period.id)
    category_ids = [
        allocation.budget_category.category_id for allocation in allocations
    ]
    recurring, other = await uow.transactions.sum_by_categories_in_range_split(
        period.period_start,
        period.period_end,
        category_ids,
        primary_currency=budget.primary_currency,
    )
    budget_category_by_category_id = {
        allocation.budget_category.category_id: allocation.budget_category_id
        for allocation in allocations
    }
    totals = {
        budget_category_by_category_id[category_id]: (
            Decimal(str(recurring.get(category_id, 0))),
            Decimal(str(other.get(category_id, 0))),
        )
        for category_id in category_ids
    }
    await uow.budget_category_allocations.reset_activity_for_period(period.id, totals)
    for allocation in allocations:
        await propagate_carryover_forward(
            uow, allocation.budget_category_id, allocation.budget_period_id
        )
    return await get_budget_summary(period.period_start, uow)
