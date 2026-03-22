"""Budget domain business logic."""

from datetime import date
from typing import List

from src.budget.schemas import BudgetCopyIn, BudgetOut
from src.interfaces import IUnitOfWork


async def copy_budget(data: BudgetCopyIn, uow: IUnitOfWork) -> List[BudgetOut]:
    """Copy budget values from one month to another."""
    source_budgets = await uow.budgets.find_all(
        filters=[],
        sort_by="category_id",
    )

    copied = []
    for budget in source_budgets.items:
        if data.overwrite:
            # Delete existing budget for target month + category
            existing = await uow.budgets.find_one(
                filters=[]
            )
            if existing:
                await uow.budgets.delete_by_id(existing.id)

        new_budget = await uow.budgets.create(
            month=data.target_month,
            budgeted=budget.budgeted,
            activity=0,
            available=budget.budgeted,
            category_id=budget.category_id,
        )
        copied.append(new_budget)

    return copied
