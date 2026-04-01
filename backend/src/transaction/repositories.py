"""Transaction domain repository."""

from calendar import monthrange
from datetime import date

from sqlalchemy import func, select, update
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

        month_start, month_end = self._month_range(month)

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

    async def sum_by_categories_in_month_split(
        self, month: date, category_ids: list[int]
    ) -> tuple[dict[int, float], dict[int, float]]:
        """Sum transaction amounts per category for a month, split by recurring vs other.

        Returns (recurring_activity, other_activity) dicts mapping category_id to total.
        """
        if not category_ids:
            return {}, {}

        month_start, month_end = self._month_range(month)

        base_where = [
            Transaction.category_id.in_(category_ids),
            Transaction.date >= month_start,
            Transaction.date <= month_end,
            Transaction.tenant_id == self._tenant_id,
            Transaction.deleted_at.is_(None),
        ]

        # Recurring activity
        recurring_stmt = (
            select(
                Transaction.category_id,
                func.coalesce(func.sum(Transaction.amount), 0).label("total"),
            )
            .where(*base_where, Transaction.recurrent_id.isnot(None))
            .group_by(Transaction.category_id)
        )

        # Other (non-recurring) activity
        other_stmt = (
            select(
                Transaction.category_id,
                func.coalesce(func.sum(Transaction.amount), 0).label("total"),
            )
            .where(*base_where, Transaction.recurrent_id.is_(None))
            .group_by(Transaction.category_id)
        )

        recurring_result = await self._session.execute(recurring_stmt)
        other_result = await self._session.execute(other_stmt)

        recurring = {
            row.category_id: float(row.total) for row in recurring_result.all()
        }
        other = {row.category_id: float(row.total) for row in other_result.all()}
        return recurring, other

    async def sum_by_account(self, account_id: int) -> float:
        """Sum all non-deleted transaction amounts for an account."""
        stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.account_id == account_id,
            Transaction.tenant_id == self._tenant_id,
            Transaction.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return float(result.scalar_one())

    async def count_by_account(self, account_id: int) -> int:
        """Count non-deleted transactions for an account."""
        stmt = select(func.count()).where(
            Transaction.account_id == account_id,
            Transaction.tenant_id == self._tenant_id,
            Transaction.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one()

    async def count_by_account_after_date(
        self, account_id: int, after_date: date
    ) -> int:
        """Count non-deleted transactions for an account after a date."""
        stmt = select(func.count()).where(
            Transaction.account_id == account_id,
            Transaction.date > after_date,
            Transaction.tenant_id == self._tenant_id,
            Transaction.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one()

    async def bulk_update_account(
        self, old_account_id: int, new_account_id: int
    ) -> int:
        """Reassign all non-deleted transactions from one account to another."""
        stmt = (
            update(Transaction)
            .where(
                Transaction.account_id == old_account_id,
                Transaction.tenant_id == self._tenant_id,
                Transaction.deleted_at.is_(None),
            )
            .values(account_id=new_account_id)
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]

    async def get_ids_by_account(self, account_id: int) -> list[int]:
        """Get all non-deleted transaction IDs for an account."""
        stmt = select(Transaction.id).where(
            Transaction.account_id == account_id,
            Transaction.tenant_id == self._tenant_id,
            Transaction.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_ids_by_account_after_date(
        self, account_id: int, after_date: date
    ) -> list[int]:
        """Get non-deleted transaction IDs for an account after a date."""
        stmt = select(Transaction.id).where(
            Transaction.account_id == account_id,
            Transaction.date > after_date,
            Transaction.tenant_id == self._tenant_id,
            Transaction.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def unlink_recurrent_ids(self, recurrent_ids: list[int]) -> int:
        """Set recurrent_id to NULL on transactions referencing given recurrent IDs."""
        if not recurrent_ids:
            return 0
        stmt = (
            update(Transaction)
            .where(
                Transaction.recurrent_id.in_(recurrent_ids),
                Transaction.tenant_id == self._tenant_id,
                Transaction.deleted_at.is_(None),
            )
            .values(recurrent_id=None)
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]

    @staticmethod
    def _month_range(month: date) -> tuple[date, date]:
        last_day = monthrange(month.year, month.month)[1]
        return date(month.year, month.month, 1), date(month.year, month.month, last_day)
