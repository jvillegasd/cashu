"""Transaction domain repository."""

from calendar import monthrange
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from src.tenant.repositories import TenantableRepository
from src.transaction.models import Transaction


class TransactionRepository(TenantableRepository[Transaction]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(Transaction, session, tenant_id)

    async def sum_by_categories_in_month(
        self, month: date, category_ids: list[int]
    ) -> dict[int, float]:
        """Sum transaction amounts per category for a given month.

        Returns a dict mapping category_id to the total amount.
        Categories with no transactions are omitted from the result.
        """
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
                Transaction.tenant_id == self._tenant_id,
                Transaction.deleted_at.is_(None),
            )
            .group_by(Transaction.category_id)
        )

        result = await self._session.execute(stmt)
        return {row.category_id: float(row.total) for row in result.all()}
