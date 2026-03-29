"""Budget allocation domain business logic."""

from calendar import monthrange
from datetime import date
from typing import List

from sqlalchemy import func, select
from src.budget_allocation.schemas import BudgetCopyIn
from src.interfaces import IUnitOfWork
from src.transaction.models import Transaction


async def compute_activity(
    uow: IUnitOfWork,
    month: date,
    category_ids: list[int],
) -> dict[int, float]:
    """Sum transaction amounts per category for a given month."""
    if not category_ids:
        return {}

    last_day = monthrange(month.year, month.month)[1]
    month_start = date(month.year, month.month, 1)
    month_end = date(month.year, month.month, last_day)

    stmt = (
        select(
            Transaction.category_id,
            func.coalesce(func.sum(Transaction.amount), 0).label("total"),
        )
        .where(
            Transaction.category_id.in_(category_ids),
            Transaction.date >= month_start,
            Transaction.date <= month_end,
            Transaction.tenant_id == uow._tenant_id,
            Transaction.deleted_at.is_(None),
        )
        .group_by(Transaction.category_id)
    )

    result = await uow.session.execute(stmt)
    return {row.category_id: float(row.total) for row in result.all()}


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
