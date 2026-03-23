"""Budget allocation domain business logic."""

from typing import List

from src.budget_allocation.schemas import BudgetCopyIn
from src.interfaces import IUnitOfWork


async def copy_budget(data: BudgetCopyIn, uow: IUnitOfWork) -> List:
    """Copy budget values from one month to another."""
    source_budgets = await uow.budgets.find_all(sort_by="category_id")

    copied = []
    for budget in source_budgets.items:
        new_budget = await uow.budgets.create(
            month=data.target_month,
            budgeted=budget.budgeted,
            activity=0,
            available=budget.budgeted,
            category_id=budget.category_id,
        )
        copied.append(new_budget)

    return copied
