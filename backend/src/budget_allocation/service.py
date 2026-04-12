"""Budget allocation domain business logic."""

from datetime import date
from typing import Any, List

from src.budget_allocation.models import Budget
from src.budget_allocation.schemas import (
    BudgetCopyIn,
    BudgetSummaryCategory,
    BudgetSummaryCategoryInfo,
    BudgetSummaryCategoryTotals,
    BudgetSummaryOut,
    BudgetSummaryTotals,
)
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
            }
        )

    category_ids = [c["category_id"] for c in all_categories]

    # 2. Get budgets for this month
    from src.constants import BRACKET_OPERATORS
    from src.pagination import PaginationParams
    from src.schemas import QueryFilter

    month_filter = [
        QueryFilter(
            field_name="month",
            operation=BRACKET_OPERATORS["[eq]"],
            value=month,
        )
    ]
    budgets = await uow.budgets.find_all(
        filters=month_filter,
        sort_by="category_id",
        pagination=PaginationParams(page=1, page_size=100),
    )
    budget_by_cat: dict[int, tuple[int, float]] = {}
    for b in budgets.items:
        budget_by_cat[b.category_id] = (b.id, float(b.budgeted))

    # 3. Get activity split by recurring vs other
    recurring_map, other_map = await uow.transactions.sum_by_categories_in_month_split(
        month, category_ids, primary_currency=primary_currency
    )

    # 4. Build per-category summaries
    categories: list[BudgetSummaryCategory] = []
    inflow_totals = BudgetSummaryTotals()
    outflow_totals = BudgetSummaryTotals()

    for cat in all_categories:
        cid = cat["category_id"]
        budget_entry = budget_by_cat.get(cid)
        budget_id = budget_entry[0] if budget_entry else None
        budgeted = budget_entry[1] if budget_entry else 0
        recurring_activity = recurring_map.get(cid, 0)
        other_activity = other_map.get(cid, 0)
        activity = recurring_activity + other_activity
        available = budgeted + activity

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
        totals.recurring_activity += recurring_activity
        totals.other_activity += other_activity

    return BudgetSummaryOut(
        month=month,
        totals={"inflow": inflow_totals, "outflow": outflow_totals},
        categories=categories,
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
