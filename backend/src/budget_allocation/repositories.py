"""Budget allocation domain repository."""

from datetime import date
from typing import TYPE_CHECKING, Optional

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from src.budget_allocation.models import Budget
from src.constants import BRACKET_OPERATORS
from src.schemas import QueryFilter
from src.tenant.repositories import TenantableRepository

if TYPE_CHECKING:
    from src.audit.context import AuditContext


class BudgetRepository(TenantableRepository[Budget]):
    def __init__(
        self,
        session: AsyncSession,
        tenant_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(Budget, session, tenant_id, audit_context=audit_context)

    async def find_by_month_and_category(
        self, month: date, category_id: int, *, for_update: bool = False
    ) -> Optional[Budget]:
        if for_update:
            stmt = (
                select(Budget)
                .where(
                    Budget.month == month,
                    Budget.category_id == category_id,
                    Budget.tenant_id == self._tenant_id,
                    Budget.deleted_at.is_(None),
                )
                .with_for_update()
            )
            result = await self._session.execute(stmt)
            return result.scalar_one_or_none()

        filters = [
            QueryFilter(
                field_name="month",
                operation=BRACKET_OPERATORS["[eq]"],
                value=month,
            ),
            QueryFilter(
                field_name="category_id",
                operation=BRACKET_OPERATORS["[eq]"],
                value=category_id,
            ),
        ]
        return await self.find_one(filters=filters)

    async def get_budgeted_by_category(self, month: date) -> dict[int, float]:
        """Return {category_id: budgeted} for all budgets in a month.

        No pagination — returns the full map in a single query.
        """
        stmt = select(Budget.category_id, Budget.budgeted).where(
            Budget.month == month,
            Budget.tenant_id == self._tenant_id,
            Budget.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return {row.category_id: float(row.budgeted) for row in result.all()}

    async def get_budget_ids_by_category(self, month: date) -> dict[int, int]:
        """Return {category_id: budget_id} for all budgets in a month."""
        stmt = select(Budget.category_id, Budget.id).where(
            Budget.month == month,
            Budget.tenant_id == self._tenant_id,
            Budget.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return {row.category_id: row.id for row in result.all()}

    async def bulk_copy_from_month(
        self, source_month: date, target_month: date, overwrite: bool
    ) -> int:
        """Copy all budgets from source_month to target_month in a single SQL statement.

        Uses INSERT...SELECT...ON CONFLICT for atomic bulk copy.
        Returns the number of rows inserted/updated.
        """
        from sqlalchemy import literal_column

        source_query = select(
            literal_column(f"'{target_month.isoformat()}'::date").label("month"),
            Budget.budgeted,
            Budget.category_id,
            Budget.tenant_id,
        ).where(
            Budget.month == source_month,
            Budget.tenant_id == self._tenant_id,
            Budget.deleted_at.is_(None),
        )

        stmt = pg_insert(Budget).from_select(
            ["month", "budgeted", "category_id", "tenant_id"],
            source_query,
        )

        conflict_columns = ["month", "category_id", "tenant_id"]
        if overwrite:
            stmt = stmt.on_conflict_do_update(
                index_elements=conflict_columns,
                set_={"budgeted": stmt.excluded.budgeted},
            )
        else:
            stmt = stmt.on_conflict_do_nothing(index_elements=conflict_columns)

        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]
