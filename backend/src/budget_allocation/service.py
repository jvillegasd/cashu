"""Budget allocation domain business logic."""

from datetime import date
from typing import List

from src.budget_allocation.schemas import BudgetCopyIn
from src.interfaces import IUnitOfWork


async def compute_activity(
    uow: IUnitOfWork,
    month: date,
    category_ids: list[int],
) -> dict[int, float]:
    """Sum transaction amounts per category for a given month."""
    return await uow.transactions.sum_by_categories_in_month(month, category_ids)


async def copy_budget(data: BudgetCopyIn, uow: IUnitOfWork) -> List:
    """Copy budget values from one month to another."""
    source_budgets = await uow.budgets.find_all(sort_by="category_id")

    copied = []
    for budget in source_budgets.items:
        new_budget = await uow.budgets.create(
            month=data.target_month,
            budgeted=budget.budgeted,
            category_id=budget.category_id,
        )
        copied.append(new_budget)

    return copied
