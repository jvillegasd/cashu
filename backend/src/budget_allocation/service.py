"""Budget allocation domain business logic."""

from datetime import date
from typing import Any, List

from src.budget_allocation.models import Budget
from src.budget_allocation.exceptions import BudgetSettingsNotInitialized
from src.budget_allocation.invalidation import (
    invalidate_carryover_for_categories as invalidate_carryover_for_categories,
    invalidate_carryover_from_period,
)
from src.budget_allocation.periods import get_adjacent_period, get_period_boundaries
from src.budget_allocation.schemas import (
    BudgetCopyIn,
    BudgetSettingsOut,
    BudgetSettingsUpdateIn,
    BudgetSuggestionsOut,
    BudgetSummaryCategory,
    BudgetSummaryCategoryInfo,
    BudgetSummaryCategoryTotals,
    BudgetSummaryOut,
    BudgetSummaryTotals,
)
from src.category.constants import RolloverType
from src.interfaces import IUnitOfWork
from src.schemas import QueryFilter


def _build_month_filter(month: date) -> list[QueryFilter]:
    from src.constants import BRACKET_OPERATORS

    return [
        QueryFilter(
            field_name="month",
            operation=BRACKET_OPERATORS["[eq]"],
            value=month,
        )
    ]


def _anchor_as_date(raw: Any) -> date | None:
    if raw is None:
        return None
    return raw.date() if hasattr(raw, "date") else raw


async def get_user_period_config(
    uow: IUnitOfWork,
    user_id: int | None = None,
) -> tuple[str, date | None, int]:
    """Return ``(period_type, anchor, interval)`` for the current user's budget book."""
    if user_id is None:
        user_id = getattr(uow, "_user_id", None)
    if user_id is None:
        raise RuntimeError("user_id required to read budget settings")

    budget_book = await uow.budget_books.get_active_by_user_id(user_id)
    if budget_book is None:
        raise BudgetSettingsNotInitialized()
    return (
        budget_book.period_type or "monthly",
        _anchor_as_date(budget_book.period_anchor),
        budget_book.period_interval or 1,
    )


def _budget_settings_out(budget_book: Any) -> BudgetSettingsOut:
    return BudgetSettingsOut(
        budget_period_type=budget_book.period_type,
        budget_period_anchor=budget_book.period_anchor,
        budget_period_interval=budget_book.period_interval,
    )


async def get_budget_settings(user_id: int, uow: IUnitOfWork) -> BudgetSettingsOut:
    budget_book = await uow.budget_books.get_active_by_user_id(user_id)
    if budget_book is None:
        raise BudgetSettingsNotInitialized()
    return _budget_settings_out(budget_book)


async def create_default_budget_settings(user_id: int, uow: IUnitOfWork) -> None:
    if await uow.budget_books.get_active_by_user_id(user_id) is None:
        await uow.budget_books.create_default_for_user_id(user_id)


async def update_budget_settings(
    user_id: int, data: BudgetSettingsUpdateIn, uow: IUnitOfWork
) -> BudgetSettingsOut:
    """Create/update the user's budget period grid and clear stale snapshots."""
    budget_book = await uow.budget_books.get_active_by_user_id(user_id)
    old_grid = None
    if budget_book is not None:
        old_grid = (
            budget_book.period_type,
            budget_book.period_anchor,
            budget_book.period_interval,
        )

    payload = data.model_dump(exclude_unset=True)
    update_data: dict[str, Any] = {}
    if "budget_period_type" in payload:
        period_type = payload["budget_period_type"]
        update_data["period_type"] = (
            period_type.value if hasattr(period_type, "value") else period_type
        )
    if "budget_period_anchor" in payload:
        update_data["period_anchor"] = payload["budget_period_anchor"]
    if "budget_period_interval" in payload:
        update_data["period_interval"] = payload["budget_period_interval"]

    if budget_book is None:
        budget_book = await uow.budget_books.create(
            user_id=user_id,
            **update_data,
        )
        await uow.carryovers.delete_all_for_tenant()
        await uow.budget_pool_balances.delete_all_for_tenant()
        return _budget_settings_out(budget_book)

    if update_data:
        budget_book = await uow.budget_books.update_by_id(
            budget_book.id,
            **update_data,
        )

    new_grid = (
        budget_book.period_type,
        budget_book.period_anchor,
        budget_book.period_interval,
    )
    if old_grid != new_grid:
        await uow.carryovers.delete_all_for_tenant()
        await uow.budget_pool_balances.delete_all_for_tenant()

    return _budget_settings_out(budget_book)


async def compute_activity(
    uow: IUnitOfWork,
    month: date,
    category_ids: list[int],
    primary_currency: str = "USD",
    *,
    period_start: date | None = None,
    period_end: date | None = None,
) -> dict[int, float]:
    """Sum transaction amounts per category for a given period.

    When ``period_start`` and ``period_end`` are provided, uses the
    explicit date range.  Otherwise falls back to calendar-month.
    """
    if period_start is not None and period_end is not None:
        return await uow.transactions.sum_by_categories_in_range(
            period_start, period_end, category_ids, primary_currency=primary_currency
        )
    return await uow.transactions.sum_by_categories_in_month(
        month, category_ids, primary_currency=primary_currency
    )


def _next_period_start(
    current_start: date,
    period_type: str,
    anchor: date | None,
    interval: int,
) -> date:
    next_start, _ = get_adjacent_period(current_start, 1, period_type, anchor, interval)
    return next_start


def _previous_period_start(
    current_start: date,
    period_type: str,
    anchor: date | None,
    interval: int,
) -> date:
    prev_start, _ = get_adjacent_period(
        current_start, -1, period_type, anchor, interval
    )
    return prev_start


def _build_periods(
    start_period: date,
    end_before: date,
    period_type: str,
    anchor: date | None,
    interval: int,
) -> list[tuple[date, date]]:
    periods: list[tuple[date, date]] = []
    cursor_start, cursor_end = get_period_boundaries(
        start_period, period_type, anchor, interval
    )
    while cursor_start < end_before:
        periods.append((cursor_start, cursor_end))
        cursor_start, cursor_end = get_adjacent_period(
            cursor_start, 1, period_type, anchor, interval
        )
    return periods


async def _walk_carryover_gap(
    uow: IUnitOfWork,
    month: date,
    gap_specs: list[dict[str, Any]],
    primary_currency: str,
    *,
    period_type: str,
    anchor: date | None,
    interval: int,
) -> dict[int, float]:
    """Compute and persist missing carryover snapshots for one or more categories."""
    if not gap_specs:
        return {}

    earliest_gap_start = min(spec["gap_start"] for spec in gap_specs)
    periods = _build_periods(earliest_gap_start, month, period_type, anchor, interval)
    if not periods:
        return {spec["category_id"]: spec["accumulated"] for spec in gap_specs}

    category_ids = [spec["category_id"] for spec in gap_specs]
    budgeted_by_period: dict[date, dict[int, float]] = {}
    activity_by_period: dict[date, dict[int, float]] = {}

    for p_start, p_end in periods:
        budgeted_by_period[p_start] = await uow.budgets.get_budgeted_by_category(
            p_start
        )
        activity_by_period[p_start] = await uow.transactions.sum_by_categories_in_range(
            p_start, p_end, category_ids, primary_currency=primary_currency
        )

    carryover: dict[int, float] = {}
    rows_to_upsert: list[dict[str, object]] = []
    for spec in gap_specs:
        cid = spec["category_id"]
        gap_start = spec["gap_start"]
        accumulated = float(spec["accumulated"])
        rollover_type = spec.get("rollover_type", RolloverType.SAME_CATEGORY)

        for p_start, _ in periods:
            if p_start < gap_start:
                continue
            budgeted = budgeted_by_period.get(p_start, {}).get(cid, 0.0)
            activity = activity_by_period.get(p_start, {}).get(cid, 0.0)
            if rollover_type == RolloverType.GENERAL_POOL:
                # Reset semantics: each period stands alone — leftover is
                # deposited into the pool ledger at period close, not
                # chained on the category's snapshot.
                accumulated = budgeted + activity
            else:
                accumulated = budgeted + activity + accumulated
            rows_to_upsert.append(
                {
                    "category_id": cid,
                    "period_start": p_start,
                    "accumulated": accumulated,
                }
            )

        carryover[cid] = accumulated

    await uow.carryovers.bulk_upsert(rows_to_upsert)
    return carryover


async def _compute_carryover_for_categories(
    uow: IUnitOfWork,
    month: date,
    categories: list[dict[str, Any]],
    primary_currency: str = "USD",
    *,
    period_type: str = "monthly",
    anchor: date | None = None,
    interval: int = 1,
) -> dict[int, float]:
    """Compute carryover amounts for categories with rollover enabled.

    Walks forward from each category's ``rollover_start_month`` to the
    period before ``month``, accumulating ``available = budgeted + activity
    + prev_carryover`` per period.  The final accumulated available becomes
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

    snapped_starts: dict[int, date] = {}
    rollover_types: dict[int, str] = {}
    for c in rollover_cats:
        raw_start = c["rollover_start_month"]
        p_start, _ = get_period_boundaries(raw_start, period_type, anchor, interval)
        snapped_starts[c["category_id"]] = p_start
        rollover_types[c["category_id"]] = c.get(
            "rollover_type", RolloverType.SAME_CATEGORY
        )

    carryover: dict[int, float] = {}
    provisional_gap_specs: list[dict[str, Any]] = []
    for cat in rollover_cats:
        cid = cat["category_id"]
        cat_start = snapped_starts[cid]
        latest = await uow.carryovers.latest_before(cid, month)
        if latest is None or latest.period_start < cat_start:
            provisional_gap_specs.append(
                {
                    "category_id": cid,
                    "gap_start": cat_start,
                    "accumulated": 0.0,
                    "rollover_type": rollover_types[cid],
                }
            )
            continue

        latest_accumulated = float(latest.accumulated)
        next_start = _next_period_start(
            latest.period_start, period_type, anchor, interval
        )
        if next_start >= month:
            carryover[cid] = latest_accumulated
            continue

        provisional_gap_specs.append(
            {
                "category_id": cid,
                "gap_start": next_start,
                "accumulated": latest_accumulated,
                "rollover_type": rollover_types[cid],
            }
        )

    if not provisional_gap_specs:
        return carryover

    locked_gap_specs: list[dict[str, Any]] = []
    for spec in sorted(provisional_gap_specs, key=lambda item: item["category_id"]):
        cid = spec["category_id"]
        await uow.toctou_lock(f"carryover:{cid}:{month.isoformat()}")
        latest = await uow.carryovers.latest_before(cid, month)
        cat_start = snapped_starts[cid]
        if latest is None or latest.period_start < cat_start:
            if latest is not None:
                await uow.carryovers.delete_before_period(cid, cat_start)
            locked_gap_specs.append(
                {
                    "category_id": cid,
                    "gap_start": cat_start,
                    "accumulated": 0.0,
                    "rollover_type": rollover_types[cid],
                }
            )
            continue

        latest_accumulated = float(latest.accumulated)
        next_start = _next_period_start(
            latest.period_start, period_type, anchor, interval
        )
        if next_start >= month:
            carryover[cid] = latest_accumulated
            continue

        locked_gap_specs.append(
            {
                "category_id": cid,
                "gap_start": next_start,
                "accumulated": latest_accumulated,
                "rollover_type": rollover_types[cid],
            }
        )

    if locked_gap_specs:
        carryover.update(
            await _walk_carryover_gap(
                uow,
                month,
                locked_gap_specs,
                primary_currency,
                period_type=period_type,
                anchor=anchor,
                interval=interval,
            )
        )

    return carryover


async def _compute_pool_balance_for_period(
    uow: IUnitOfWork,
    p_start: date,
    all_categories: list[dict[str, Any]],
    *,
    period_type: str,
    anchor: date | None,
    interval: int,
) -> tuple[float, float]:
    """Walk and persist the general-pool ledger up through ``p_start``.

    Returns ``(carryover_in, deposits)`` for ``p_start`` — the pool
    capacity available to assign during this period. Withdrawals during
    ``p_start`` are derived from the period's outflow vs inflow gap and
    capped at pool capacity; the next period inherits ``carryover_out =
    capacity - withdrawals``, enforcing "once assigned, it's gone".
    """
    general_pool_cats = [
        c
        for c in all_categories
        if c.get("rollover_type") == RolloverType.GENERAL_POOL
        and c.get("rollover_start_month") is not None
        and not c.get("is_income", False)
    ]
    if not general_pool_cats:
        return 0.0, 0.0

    snapped_rollover_starts = [
        get_period_boundaries(c["rollover_start_month"], period_type, anchor, interval)[
            0
        ]
        for c in general_pool_cats
    ]
    earliest_rollover_start = min(snapped_rollover_starts)
    pool_first_period = _next_period_start(
        earliest_rollover_start, period_type, anchor, interval
    )
    if pool_first_period > p_start:
        return 0.0, 0.0

    await uow.toctou_lock(f"pool_balance:{p_start.isoformat()}")

    cached = await uow.budget_pool_balances.find_for_period(p_start)
    if cached is not None:
        return float(cached.carryover_in), float(cached.deposits)

    latest_pool = await uow.budget_pool_balances.latest_before(p_start)
    if latest_pool is None:
        gap_start = pool_first_period
        carryover_in = 0.0
    else:
        gap_start = _next_period_start(
            latest_pool.period_start, period_type, anchor, interval
        )
        carryover_in = float(latest_pool.carryover_out)

    if gap_start > p_start:
        return 0.0, 0.0

    periods_to_compute: list[date] = []
    cursor = gap_start
    while cursor <= p_start:
        periods_to_compute.append(cursor)
        cursor = _next_period_start(cursor, period_type, anchor, interval)

    general_pool_cat_ids = sorted({c["category_id"] for c in general_pool_cats})
    income_cat_ids = {
        c["category_id"] for c in all_categories if c.get("is_income", False)
    }

    rows_to_upsert: list[dict[str, object]] = []
    result_carryover_in = 0.0
    result_deposits = 0.0

    for period in periods_to_compute:
        prev_period = _previous_period_start(period, period_type, anchor, interval)
        deposits = await uow.carryovers.sum_accumulated_for_categories_at_period(
            general_pool_cat_ids, prev_period
        )

        budget_by_cat = await uow.budgets.get_budgeted_by_category(period)
        inflow_b = sum(
            amt for cid, amt in budget_by_cat.items() if cid in income_cat_ids
        )
        outflow_b = sum(
            amt for cid, amt in budget_by_cat.items() if cid not in income_cat_ids
        )

        capacity = carryover_in + deposits
        gap_amount = max(0.0, outflow_b - inflow_b)
        withdrawals = min(capacity, gap_amount) if capacity > 0 else 0.0
        carryover_out = capacity - withdrawals

        rows_to_upsert.append(
            {
                "period_start": period,
                "deposits": deposits,
                "withdrawals": withdrawals,
                "carryover_in": carryover_in,
                "carryover_out": carryover_out,
            }
        )

        if period == p_start:
            result_carryover_in = carryover_in
            result_deposits = deposits

        carryover_in = carryover_out

    if rows_to_upsert:
        await uow.budget_pool_balances.bulk_upsert(rows_to_upsert)

    return result_carryover_in, result_deposits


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
    """Build a complete budget summary for a period.

    When ``period_start`` and ``period_end`` are provided, transaction
    activity is queried within those boundaries.  Otherwise ``month`` is
    treated as a calendar-month first-of-month date for backward compat.
    """
    # Resolve effective period boundaries
    p_start = period_start if period_start is not None else month
    p_end = period_end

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

    # 2. Get budgets for this period (month column stores period_start)
    budget_by_cat = await uow.budgets.get_budgeted_by_category(p_start)

    budget_id_by_cat = await uow.budgets.get_budget_ids_by_category(p_start)

    # 3. Get activity split by recurring vs other
    if p_end is not None:
        (
            recurring_map,
            other_map,
        ) = await uow.transactions.sum_by_categories_in_range_split(
            p_start, p_end, category_ids, primary_currency=primary_currency
        )
    else:
        (
            recurring_map,
            other_map,
        ) = await uow.transactions.sum_by_categories_in_month_split(
            month, category_ids, primary_currency=primary_currency
        )

    # 4. Compute carryover for categories with rollover enabled
    carryover_map = await _compute_carryover_for_categories(
        uow,
        p_start,
        all_categories,
        primary_currency,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
    )

    # 5. Compute the tenant-wide pool ledger up through this period. Under
    # Option A, the general-pool carryover surfaced to the frontend is the
    # pool's capacity (carryover_in + deposits), not the sum of individual
    # category accumulateds. Withdrawals during prior periods are
    # subtracted at period close so an assignment to one category cannot
    # be re-deposited into the pool the following period.
    pool_carryover_in, pool_deposits = await _compute_pool_balance_for_period(
        uow,
        p_start,
        all_categories,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
    )
    general_pool_carryover = pool_carryover_in + pool_deposits

    # 6. Build per-category summaries
    categories: list[BudgetSummaryCategory] = []
    inflow_totals = BudgetSummaryTotals()
    outflow_totals = BudgetSummaryTotals()

    for cat in all_categories:
        cid = cat["category_id"]
        budget_id = budget_id_by_cat.get(cid)
        budgeted = budget_by_cat.get(cid, 0)
        recurring_activity = recurring_map.get(cid, 0)
        other_activity = other_map.get(cid, 0)
        activity = recurring_activity + other_activity
        rollover_type = cat.get("rollover_type", RolloverType.NONE)

        # Compute per-category carryover contribution. SAME_CATEGORY rolls
        # the chained accumulated into the row; GENERAL_POOL contributes
        # solely to the pool ledger (capacity surfaced separately).
        raw_carryover = carryover_map.get(cid, 0)

        if rollover_type == RolloverType.SAME_CATEGORY:
            carryover = raw_carryover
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
        period_start=p_start,
        period_end=p_end,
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
    *,
    period_start: date | None = None,
    period_end: date | None = None,
    period_type: str = "monthly",
    anchor: date | None = None,
    interval: int = 1,
) -> float:
    """Compute a single category's available balance for the given period.

    Mirrors the same arithmetic ``get_budget_summary`` uses so the move
    validation matches what the user sees in the UI: ``budgeted + activity
    + same_category_carryover``. General-pool carryover is intentionally
    excluded — it lives in the shared pool, not on the category itself.
    """
    p_start = period_start if period_start is not None else month

    budget = await uow.budgets.find_by_month_and_category(p_start, category_id)
    budgeted = float(budget.budgeted) if budget else 0.0

    activity_map = await compute_activity(
        uow,
        month,
        [category_id],
        primary_currency=primary_currency,
        period_start=period_start,
        period_end=period_end,
    )
    activity = activity_map.get(category_id, 0.0)

    carryover = 0.0
    if rollover_type == RolloverType.SAME_CATEGORY:
        carryover_map = await _compute_carryover_for_categories(
            uow,
            p_start,
            [
                {
                    "category_id": category_id,
                    "rollover_type": rollover_type,
                    "rollover_start_month": rollover_start_month,
                    "is_income": is_income,
                }
            ],
            primary_currency,
            period_type=period_type,
            anchor=anchor,
            interval=interval,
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
    *,
    period_start: date | None = None,
    period_end: date | None = None,
    period_type: str = "monthly",
    anchor: date | None = None,
    interval: int = 1,
) -> tuple[float, float]:
    """Move budget between two outflow categories for a given period.

    Validates both categories exist within the tenant, are not income,
    and that the source has enough available balance to cover the move.
    On success, decreases ``budgeted`` on the source and increases it on
    the target, creating budget records via upsert as needed.

    Returns ``(from_new_budgeted, to_new_budgeted)``.
    """
    from fastapi import HTTPException, status
    from src.exceptions import NotFound

    p_start = period_start if period_start is not None else month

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

    # 3. Serialize read-modify-write on the source envelope. A row-level
    # FOR UPDATE lock cannot protect the case where the source has
    # available balance from activity/carryover but no budget row yet —
    # two concurrent moves would both read stale data. Advisory lock
    # exists regardless of row presence and is released at commit/rollback.
    await uow.toctou_lock(f"move_budget:{from_category_id}:{p_start.isoformat()}")

    from_budget = await uow.budgets.find_by_month_and_category(
        p_start, from_category_id, for_update=True
    )
    from_old = float(from_budget.budgeted) if from_budget else 0

    # 4. Compute source's current available and reject if it cannot cover
    # the move.  The lock acquired above blocks concurrent moves while
    # this check runs.
    from_available = await _compute_category_available(
        uow,
        month,
        from_category_id,
        from_category.rollover_type,
        from_category.rollover_start_month,
        _is_income(from_category),
        primary_currency=primary_currency,
        period_start=period_start,
        period_end=period_end,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
    )
    if amount > from_available:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Source category has {from_available:.2f} available, "
                f"cannot move {amount:.2f}."
            ),
        )
    from_new = from_old - amount

    if from_budget:
        await uow.budgets.update_by_id(from_budget.id, budgeted=from_new)
    else:
        await uow.budgets.create(
            month=p_start, budgeted=from_new, category_id=from_category_id
        )

    # 6. Upsert target: increase budgeted.
    to_budget = await uow.budgets.find_by_month_and_category(
        p_start, to_category_id, for_update=True
    )
    to_old = float(to_budget.budgeted) if to_budget else 0
    to_new = to_old + amount

    if to_budget:
        await uow.budgets.update_by_id(to_budget.id, budgeted=to_new)
    else:
        await uow.budgets.create(
            month=p_start, budgeted=to_new, category_id=to_category_id
        )

    await invalidate_carryover_from_period(
        uow,
        from_category_id,
        p_start,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
    )
    await invalidate_carryover_from_period(
        uow,
        to_category_id,
        p_start,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
    )

    return from_new, to_new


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
    """Compute contextual suggestions for setting a budget amount."""
    p_start = period_start if period_start is not None else month

    # Previous period data
    prev_start, prev_end = get_adjacent_period(
        p_start, -1, period_type, anchor, interval
    )

    prev_budget = await uow.budgets.find_by_month_and_category(prev_start, category_id)
    prev_budgeted = float(prev_budget.budgeted) if prev_budget else None

    prev_activity_map = await uow.transactions.sum_by_categories_in_range(
        prev_start, prev_end, [category_id], primary_currency=primary_currency
    )
    prev_activity_raw = prev_activity_map.get(category_id)
    prev_activity = abs(prev_activity_raw) if prev_activity_raw is not None else None

    # 3-period average activity
    activity_values: list[float] = []
    cursor_start = prev_start
    for _ in range(3):
        cursor_start_b, cursor_end_b = get_period_boundaries(
            cursor_start, period_type, anchor, interval
        )
        act_map = await uow.transactions.sum_by_categories_in_range(
            cursor_start_b,
            cursor_end_b,
            [category_id],
            primary_currency=primary_currency,
        )
        val = act_map.get(category_id)
        if val is not None:
            activity_values.append(abs(val))
        cursor_start, _ = get_adjacent_period(
            cursor_start_b, -1, period_type, anchor, interval
        )

    average_activity_3m = (
        round(sum(activity_values) / len(activity_values), 2)
        if activity_values
        else None
    )

    # Recurring total for this category in the current period
    if period_end is not None:
        recurring_map, _ = await uow.transactions.sum_by_categories_in_range_split(
            p_start, period_end, [category_id], primary_currency=primary_currency
        )
    else:
        recurring_map, _ = await uow.transactions.sum_by_categories_in_month_split(
            month, [category_id], primary_currency=primary_currency
        )
    recurring_raw = recurring_map.get(category_id)
    recurring_total = abs(recurring_raw) if recurring_raw is not None else None

    # Left to budget: income available minus what has already been assigned
    # to outflow categories. Outflow ``budgeted`` values are stored positive
    # in the DB (the amount earmarked), so this is a subtraction — not an
    # addition. General-pool carryover is included on the inflow side since
    # it represents unassigned money from previous periods.
    summary = await get_budget_summary(
        month,
        uow,
        primary_currency=primary_currency,
        period_start=period_start,
        period_end=period_end,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
    )
    inflow = summary.totals.get("inflow", BudgetSummaryTotals())
    # Compute inflow available using the same base_income formula as the
    # frontend so the "left to budget" chip matches the sidebar.
    if base_income == "current":
        inflow_available = inflow.activity
    elif base_income == "larger":
        inflow_available = max(inflow.budgeted, inflow.activity)
    else:  # "expected" (default)
        inflow_available = inflow.budgeted
    outflow_budgeted = summary.totals.get("outflow", BudgetSummaryTotals()).budgeted
    left_to_budget = (
        inflow_available + summary.general_pool_carryover - outflow_budgeted
    )

    return BudgetSuggestionsOut(
        previous_budgeted=prev_budgeted,
        previous_activity=prev_activity,
        average_activity_3m=average_activity_3m,
        recurring_total=recurring_total,
        left_to_budget=left_to_budget,
    )


async def upsert_budget(
    month: date,
    category_id: int,
    budgeted: float,
    uow: IUnitOfWork,
    *,
    period_type: str = "monthly",
    anchor: date | None = None,
    interval: int = 1,
) -> tuple[Budget, bool]:
    """Create or update a budget row and invalidate downstream carryover."""
    existing = await uow.budgets.find_by_month_and_category(month, category_id)
    if existing:
        budget = await uow.budgets.update_by_id(existing.id, budgeted=budgeted)
        created = False
    else:
        budget = await uow.budgets.create(
            month=month, budgeted=budgeted, category_id=category_id
        )
        created = True

    await invalidate_carryover_from_period(
        uow,
        category_id,
        month,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
    )
    return budget, created


async def update_budget_by_id(
    budget_id: int,
    budgeted: float | None,
    uow: IUnitOfWork,
    *,
    period_type: str = "monthly",
    anchor: date | None = None,
    interval: int = 1,
) -> Budget:
    """Update a budget row and invalidate downstream carryover."""
    if budgeted is None:
        return await uow.budgets.get_by_id(budget_id)
    budget = await uow.budgets.update_by_id(budget_id, budgeted=budgeted)
    await invalidate_carryover_from_period(
        uow,
        budget.category_id,
        budget.month,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
    )
    return budget


async def delete_budget_by_id(
    budget_id: int,
    uow: IUnitOfWork,
    *,
    period_type: str = "monthly",
    anchor: date | None = None,
    interval: int = 1,
) -> Budget:
    """Delete a budget row and invalidate downstream carryover."""
    budget = await uow.budgets.get_by_id(budget_id)
    await uow.budgets.delete_by_id(budget_id)
    await invalidate_carryover_from_period(
        uow,
        budget.category_id,
        budget.month,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
    )
    return budget


async def clear_budgets_for_period(
    month: date,
    uow: IUnitOfWork,
    *,
    period_type: str = "monthly",
    anchor: date | None = None,
    interval: int = 1,
) -> int:
    """Soft-delete all budgets in a period and invalidate affected carryover.

    Honours the project-wide soft-delete rule: every ``budget`` row
    keeps its history and audit trail via ``delete_by_id``. The loop
    fetches every matching row (``page=-1``) so the invalidation pass
    covers all affected categories rather than the first page.
    """
    from src.pagination import PaginationParams

    budgets = await uow.budgets.find_all(
        filters=_build_month_filter(month),
        pagination=PaginationParams(page=-1),
    )
    category_ids = sorted({budget.category_id for budget in budgets.items})
    for budget in budgets.items:
        await uow.budgets.delete_by_id(budget.id)
    for category_id in category_ids:
        await invalidate_carryover_from_period(
            uow,
            category_id,
            month,
            period_type=period_type,
            anchor=anchor,
            interval=interval,
        )
    return len(budgets.items)


async def copy_budget(
    data: BudgetCopyIn,
    uow: IUnitOfWork,
    *,
    period_type: str = "monthly",
    anchor: date | None = None,
    interval: int = 1,
) -> List[Budget]:
    """Copy budget values from one month to another using bulk INSERT...SELECT.

    If overwrite is False, skips categories that already have a budget in the target month.
    If overwrite is True, updates existing budgets with the source values.
    Only categories whose target-month budget actually changed have
    their rollover snapshots invalidated, so repeated copies do not
    throw away warm carryover rows for untouched categories.
    """
    from src.pagination import PaginationParams

    source_ids = set(
        (await uow.budgets.get_budgeted_by_category(data.source_month)).keys()
    )
    target_ids_before = set(
        (await uow.budgets.get_budgeted_by_category(data.target_month)).keys()
    )

    await uow.budgets.bulk_copy_from_month(
        source_month=data.source_month,
        target_month=data.target_month,
        overwrite=data.overwrite,
    )

    if data.overwrite:
        affected_ids = source_ids
    else:
        affected_ids = source_ids - target_ids_before

    for category_id in sorted(affected_ids):
        await invalidate_carryover_from_period(
            uow,
            category_id,
            data.target_month,
            period_type=period_type,
            anchor=anchor,
            interval=interval,
        )

    result = await uow.budgets.find_all(
        filters=_build_month_filter(data.target_month),
        sort_by="category_id",
        pagination=PaginationParams(page=-1),
    )
    return result.items
