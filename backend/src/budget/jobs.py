"""Budget scheduled jobs."""

import asyncio
import logging
from datetime import date

from sqlalchemy import select
from src.budget.materialization import (
    materialization_window_right_edge,
    materialize_window_sql,
)
from src.budget.models import Budget
from src.settings import settings
from src.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)

# Cursor-side fetch chunk for the tenant stream. Bounds memory: at any
# moment we only hold ``PARTITION_SIZE`` budget rows in flight, regardless
# of total tenant count.
PARTITION_SIZE = 500


async def _materialize_one(
    budget_id: int,
    tenant_id: int,
    today: date,
    sem: asyncio.Semaphore,
) -> None:
    """Materialize the rolling window for a single tenant, gated by ``sem``.

    Tenants whose ``last_extended_through`` already covers the current right
    edge are no-ops — the column is checked before any allocation work runs."""
    async with sem:
        async with UnitOfWork(tenant_id=tenant_id) as uow:
            budget = await uow.budgets.get_by_id(budget_id)
            right_edge = materialization_window_right_edge(today, budget)
            if (
                budget.last_extended_through is not None
                and budget.last_extended_through >= right_edge
            ):
                return
            await materialize_window_sql(uow, budget, today)
            budget.last_extended_through = right_edge
            await uow.session.flush()


async def run_daily_budget_materialization() -> None:
    """Extend each active budget's rolling materialized window."""
    today = date.today()
    sem = asyncio.Semaphore(settings.BUDGET_MATERIALIZATION_CONCURRENCY)

    async with UnitOfWork() as uow:
        result = await uow.session.stream(
            select(Budget.id, Budget.tenant_id)
            .where(Budget.deleted_at.is_(None))
            .execution_options(yield_per=PARTITION_SIZE)
        )
        async for partition in result.partitions():
            rows: list[tuple[int, int]] = [(r[0], r[1]) for r in partition]
            if not rows:
                continue
            outcomes = await asyncio.gather(
                *(_materialize_one(b_id, t_id, today, sem) for b_id, t_id in rows),
                return_exceptions=True,
            )
            for (b_id, t_id), outcome in zip(rows, outcomes, strict=True):
                if isinstance(outcome, BaseException):
                    logger.error(
                        "budget materialization failed (budget_id=%s, tenant_id=%s)",
                        b_id,
                        t_id,
                        exc_info=outcome,
                    )


if __name__ == "__main__":
    asyncio.run(run_daily_budget_materialization())
