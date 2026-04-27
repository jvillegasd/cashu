"""Budget scheduled jobs."""

import asyncio
from datetime import date

from sqlalchemy import select
from src.budget.materialization import materialize_window
from src.budget.models import Budget
from src.unit_of_work import UnitOfWork


async def run_daily_budget_materialization() -> None:
    """Extend each active budget's rolling materialized window."""
    async with UnitOfWork() as uow:
        result = await uow.session.execute(
            select(Budget).where(Budget.deleted_at.is_(None))
        )
        budgets = list(result.scalars().all())
        for budget in budgets:
            tenant_uow = UnitOfWork(tenant_id=budget.tenant_id)
            async with tenant_uow as scoped:
                scoped_budget = await scoped.budgets.get_by_id(budget.id)
                await materialize_window(scoped, scoped_budget, date.today())


if __name__ == "__main__":
    asyncio.run(run_daily_budget_materialization())
