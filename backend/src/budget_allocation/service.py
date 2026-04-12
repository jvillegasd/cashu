"""Budget allocation domain business logic."""

from datetime import date
from typing import Any, List

from src.budget_allocation.models import Budget
from src.budget_allocation.schemas import (
    BudgetCopyIn,
    BudgetSuggestionsOut,
    BudgetSummaryCategory,
    BudgetSummaryCategoryInfo,
    BudgetSummaryCategoryTotals,
    BudgetSummaryOut,
    BudgetSummaryTotals,
)
from src.category.constants import RolloverType
from src.interfaces import IUnitOfWork


async def compute_activity(
    uow: IUnitOfWork,
    month: date,
    category_ids: list[int],
    primary_currency: str = "USD",
) -> dict[int, float]:
    """Sum transaction amounts per category for a given month."""
    return await uow.transactions.sum_by_categories_in_month(
        month, category_ids, primary_currency=primary_currency
    )


def _next_month(d: date) -> date:
    """Return the first day of the month after ``d``."""
    if d.month == 12:
        return date(d.year + 1, 1, 1)
    return date(d.year, d.month + 1, 1)


async def _compute_carryover_for_categories(
    uow: IUnitOfWork,
    month: date,
    categories: list[dict[str, Any]],
) -> dict[int, float]:
    """Compute carryover amounts for categories with rollover enabled.

    Walks forward from each category's ``rollover_start_month`` to the month
    before ``month``, accumulating ``available = budgeted + activity +
    prev_carryover`` per month. The final accumulated available becomes
    the carryover into ``month``.

    Returns ``{category_id: carryover_amount}``.
    """
    rollover_cats = [
        c
        for c in categories
        if c.get("rollover_type", RolloverType.NONE) != RolloverType.NONE
        and c.get("rollover_start_month") is not None
        and c["rollover_start_month"] < month
        and not c.get("is_income", False)
    ]

    if not rollover_cats:
        return {}

    # Find the earliest start month across all rollover categories
    earliest_start = min(c["rollover_start_month"] for c in rollover_cats)

    # Build list of months from earliest_start to the month before `month`
    months: list[date] = []
    cursor = earliest_start
    while cursor < month:
        months.append(cursor)
        cursor = _next_month(cursor)

    if not months:
        return {}

    rollover_cat_ids = [c["category_id"] for c in rollover_cats]

    # Batch-fetch budgeted amounts and activity for all relevant months
    budgeted_by_month: dict[date, dict[int, float]] = {}
    activity_by_month: dict[date, dict[int, float]] = {}

    for m in months:
        budgeted_by_month[m] = await uow.budgets.get_budgeted_by_category(m)
        activity_by_month[m] = await uow.transactions.sum_by_categories_in_month(
            m, rollover_cat_ids
        )

    # Compute carryover iteratively for each category
    carryover: dict[int, float] = {}
    for cat in rollover_cats:
        cid = cat["category_id"]
        start = cat["rollover_start_month"]
        accumulated = 0.0

        for m in months:
            if m < start:
                continue
            budgeted = budgeted_by_month.get(m, {}).get(cid, 0)
            activity = activity_by_month.get(m, {}).get(cid, 0)
            available = budgeted + activity + accumulated
            accumulated = available

        carryover[cid] = accumulated

    return carryover


async def get_budget_summary(
    month: date, uow: IUnitOfWork, primary_currency: str = "USD"
) -> BudgetSummaryOut:
    """Build a complete budget summary for a month."""
    # 1. Get visible categories with group info
    groups = await uow.category_groups.find_visible()

    all_categories: list[dict[str, Any]] = []
    for g in groups.items:
        for c in g.categories:
            if c.hidden:
                continue
            all_categories.append(
                {
                    "category_id": c.id,
                    "category_name": c.name,
                    "group_id": g.id,
                    "group_name": g.name,
                    "is_income": g.treat_as_income or c.treat_as_income,
                    "rollover_type": c.rollover_type,
                    "rollover_start_month": c.rollover_start_month,
                }
            )

    # Include ungrouped visible categories
    ungrouped = await uow.categories.find_ungrouped_visible()
    for c in ungrouped.items:
        all_categories.append(
            {
                "category_id": c.id,
                "category_name": c.name,
                "group_id": None,
                "group_name": None,
                "is_income": c.treat_as_income,
                "rollover_type": c.rollover_type,
                "rollover_start_month": c.rollover_start_month,
            }
        )

    category_ids = [c["category_id"] for c in all_categories]

    # 2. Get budgets for this month
    budget_by_cat = await uow.budgets.get_budgeted_by_category(month)

    budget_id_by_cat = await uow.budgets.get_budget_ids_by_category(month)

    # 3. Get activity split by recurring vs other
    recurring_map, other_map = await uow.transactions.sum_by_categories_in_month_split(
        month, category_ids, primary_currency=primary_currency
    )

    # 4. Compute carryover for categories with rollover enabled
    carryover_map = await _compute_carryover_for_categories(uow, month, all_categories)

    # 5. Build per-category summaries
    categories: list[BudgetSummaryCategory] = []
    inflow_totals = BudgetSummaryTotals()
    outflow_totals = BudgetSummaryTotals()
    general_pool_carryover = 0.0

    for cat in all_categories:
        cid = cat["category_id"]
        budget_id = budget_id_by_cat.get(cid)
        budgeted = budget_by_cat.get(cid, 0)
        recurring_activity = recurring_map.get(cid, 0)
        other_activity = other_map.get(cid, 0)
        activity = recurring_activity + other_activity
        rollover_type = cat.get("rollover_type", RolloverType.NONE)

        # Compute carryover contribution
        raw_carryover = carryover_map.get(cid, 0)

        if rollover_type == RolloverType.SAME_CATEGORY:
            carryover = raw_carryover
        elif rollover_type == RolloverType.GENERAL_POOL:
            general_pool_carryover += raw_carryover
            carryover = 0.0
        else:
            carryover = 0.0

        available = budgeted + activity + carryover

        cat_summary = BudgetSummaryCategory(
            category=BudgetSummaryCategoryInfo(
                id=cid,
                name=cat["category_name"],
                group_id=cat["group_id"],
                group_name=cat["group_name"],
                is_income=cat["is_income"],
            ),
            totals=BudgetSummaryCategoryTotals(
                budget_id=budget_id,
                budgeted=budgeted,
                activity=activity,
                available=available,
                carryover=carryover,
                recurring_activity=recurring_activity,
                other_activity=other_activity,
            ),
        )
        categories.append(cat_summary)

        # Aggregate into inflow/outflow totals
        totals = inflow_totals if cat["is_income"] else outflow_totals
        totals.budgeted += budgeted
        totals.activity += activity
        totals.available += available
        totals.carryover += carryover
        totals.recurring_activity += recurring_activity
        totals.other_activity += other_activity

    return BudgetSummaryOut(
        month=month,
        totals={"inflow": inflow_totals, "outflow": outflow_totals},
        categories=categories,
        general_pool_carryover=general_pool_carryover,
    )


async def _compute_category_available(
    uow: IUnitOfWork,
    month: date,
    category_id: int,
    rollover_type: str,
    rollover_start_month: date | None,
    is_income: bool,
    primary_currency: str = "USD",
) -> float:
    """Compute a single category's available balance for the given month.

    Mirrors the same arithmetic ``get_budget_summary`` uses so the move
    validation matches what the user sees in the UI: ``budgeted + activity
    + same_category_carryover``. General-pool carryover is intentionally
    excluded — it lives in the shared pool, not on the category itself.
    """
    budget = await uow.budgets.find_by_month_and_category(month, category_id)
    budgeted = float(budget.budgeted) if budget else 0.0

    activity_map = await uow.transactions.sum_by_categories_in_month(
        month, [category_id], primary_currency=primary_currency
    )
    activity = activity_map.get(category_id, 0.0)

    carryover = 0.0
    if rollover_type == RolloverType.SAME_CATEGORY:
        carryover_map = await _compute_carryover_for_categories(
            uow,
            month,
            [
                {
                    "category_id": category_id,
                    "rollover_type": rollover_type,
                    "rollover_start_month": rollover_start_month,
                    "is_income": is_income,
                }
            ],
        )
        carryover = carryover_map.get(category_id, 0.0)

    return budgeted + activity + carryover


async def move_budget(
    month: date,
    from_category_id: int,
    to_category_id: int,
    amount: float,
    uow: IUnitOfWork,
    primary_currency: str = "USD",
) -> tuple[float, float]:
    """Move budget between two outflow categories for a given month.

    Validates both categories exist within the tenant, are not income,
    and that the source has enough available balance to cover the move.
    On success, decreases ``budgeted`` on the source and increases it on
    the target, creating budget records via upsert as needed.

    Returns ``(from_new_budgeted, to_new_budgeted)``.
    """
    from fastapi import HTTPException, status

    from src.exceptions import NotFound

    # 1. Load both categories within tenant scope. ``get_by_id`` raises
    # NotFound for missing or soft-deleted rows and the tenantable repo
    # restricts to the current tenant.
    try:
        from_category = await uow.categories.get_by_id(from_category_id)
    except NotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Source category {from_category_id} not found.",
        )
    try:
        to_category = await uow.categories.get_by_id(to_category_id)
    except NotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Target category {to_category_id} not found.",
        )

    # 2. Reject income categories (move only applies to outflow envelopes).
    # Inherit the income flag from the group when the category is grouped.
    def _is_income(cat: Any) -> bool:
        if cat.treat_as_income:
            return True
        if cat.category_group is not None and cat.category_group.treat_as_income:
            return True
        return False

    if _is_income(from_category) or _is_income(to_category):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Move is only supported between outflow categories.",
        )

    # 3. Compute source's current available and reject if it cannot cover
    # the move. Available uses the same formula as the budget summary so
    # the user sees a consistent balance.
    from_available = await _compute_category_available(
        uow,
        month,
        from_category_id,
        from_category.rollover_type,
        from_category.rollover_start_month,
        _is_income(from_category),
        primary_currency=primary_currency,
    )
    if amount > from_available:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Source category has ${from_available:.2f} available, "
                f"cannot move ${amount:.2f}."
            ),
        )

    # 4. Upsert source: decrease budgeted (FOR UPDATE prevents concurrent moves).
    from_budget = await uow.budgets.find_by_month_and_category(
        month, from_category_id, for_update=True
    )
    from_old = float(from_budget.budgeted) if from_budget else 0
    from_new = from_old - amount

    if from_budget:
        await uow.budgets.update_by_id(from_budget.id, budgeted=from_new)
    else:
        await uow.budgets.create(
            month=month, budgeted=from_new, category_id=from_category_id
        )

    # 5. Upsert target: increase budgeted.
    to_budget = await uow.budgets.find_by_month_and_category(
        month, to_category_id, for_update=True
    )
    to_old = float(to_budget.budgeted) if to_budget else 0
    to_new = to_old + amount

    if to_budget:
        await uow.budgets.update_by_id(to_budget.id, budgeted=to_new)
    else:
        await uow.budgets.create(
            month=month, budgeted=to_new, category_id=to_category_id
        )

    return from_new, to_new


async def get_budget_suggestions(
    month: date,
    category_id: int,
    uow: IUnitOfWork,
    primary_currency: str = "USD",
) -> BudgetSuggestionsOut:
    """Compute contextual suggestions for setting a budget amount."""
    # Previous month data
    prev_month = (
        date(month.year, month.month - 1, 1)
        if month.month > 1
        else date(month.year - 1, 12, 1)
    )

    prev_budget = await uow.budgets.find_by_month_and_category(prev_month, category_id)
    prev_budgeted = float(prev_budget.budgeted) if prev_budget else None

    prev_activity_map = await uow.transactions.sum_by_categories_in_month(
        prev_month, [category_id], primary_currency=primary_currency
    )
    prev_activity_raw = prev_activity_map.get(category_id)
    prev_activity = abs(prev_activity_raw) if prev_activity_raw is not None else None

    # 3-month average activity
    activity_values: list[float] = []
    cursor = prev_month
    for _ in range(3):
        act_map = await uow.transactions.sum_by_categories_in_month(
            cursor, [category_id], primary_currency=primary_currency
        )
        val = act_map.get(category_id)
        if val is not None:
            activity_values.append(abs(val))
        if cursor.month == 1:
            cursor = date(cursor.year - 1, 12, 1)
        else:
            cursor = date(cursor.year, cursor.month - 1, 1)

    average_activity_3m = (
        round(sum(activity_values) / len(activity_values), 2)
        if activity_values
        else None
    )

    # Recurring total for this category
    recurring_map, _ = await uow.transactions.sum_by_categories_in_month_split(
        month, [category_id], primary_currency=primary_currency
    )
    recurring_raw = recurring_map.get(category_id)
    recurring_total = abs(recurring_raw) if recurring_raw else None

    # Left to budget: income available minus what has already been assigned
    # to outflow categories. Outflow ``budgeted`` values are stored positive
    # in the DB (the amount earmarked), so this is a subtraction — not an
    # addition. General-pool carryover is included on the inflow side since
    # it represents unassigned money from previous periods.
    summary = await get_budget_summary(month, uow, primary_currency=primary_currency)
    inflow_available = summary.totals.get("inflow", BudgetSummaryTotals()).available
    outflow_budgeted = summary.totals.get("outflow", BudgetSummaryTotals()).budgeted
    left_to_budget = (
        inflow_available + summary.general_pool_carryover - outflow_budgeted
    )

    return BudgetSuggestionsOut(
        previous_budgeted=prev_budgeted,
        previous_activity=prev_activity,
        average_activity_3m=average_activity_3m,
        recurring_total=recurring_total,
        left_to_budget=max(left_to_budget, 0),
    )


async def copy_budget(data: BudgetCopyIn, uow: IUnitOfWork) -> List[Budget]:
    """Copy budget values from one month to another using bulk INSERT...SELECT.

    If overwrite is False, skips categories that already have a budget in the target month.
    If overwrite is True, updates existing budgets with the source values.
    """
    from src.constants import BRACKET_OPERATORS
    from src.schemas import QueryFilter

    await uow.budgets.bulk_copy_from_month(
        source_month=data.source_month,
        target_month=data.target_month,
        overwrite=data.overwrite,
    )

    # Return the target month budgets for API response
    target_filters = [
        QueryFilter(
            field_name="month",
            operation=BRACKET_OPERATORS["[eq]"],
            value=data.target_month,
        ),
    ]
    result = await uow.budgets.find_all(filters=target_filters, sort_by="category_id")
    return result.items
