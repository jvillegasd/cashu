"""Budget allocation domain repository."""

from datetime import date
from typing import TYPE_CHECKING, Optional

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from src.budget_allocation.models import (
    Budget,
    BudgetBook,
    BudgetCarryover,
    BudgetPoolBalance,
)
from src.constants import BRACKET_OPERATORS
from src.repository import BaseRepository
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
        index_where = Budget.deleted_at.is_(None)
        if overwrite:
            stmt = stmt.on_conflict_do_update(
                index_elements=conflict_columns,
                index_where=index_where,
                set_={"budgeted": stmt.excluded.budgeted},
            )
        else:
            stmt = stmt.on_conflict_do_nothing(
                index_elements=conflict_columns,
                index_where=index_where,
            )

        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]


class BudgetBookRepository(BaseRepository[BudgetBook]):
    """Repository for user-owned budget settings."""

    def __init__(
        self,
        session: AsyncSession,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(BudgetBook, session, audit_context=audit_context)

    async def get_active_by_user_id(self, user_id: int) -> Optional[BudgetBook]:
        stmt = select(BudgetBook).where(
            BudgetBook.user_id == user_id,
            BudgetBook.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_default_for_user_id(self, user_id: int) -> BudgetBook:
        return await self.create(user_id=user_id)


class BudgetCarryoverRepository(TenantableRepository[BudgetCarryover]):
    """Repository for derived rollover snapshots."""

    __audit_skip__ = True

    def __init__(
        self,
        session: AsyncSession,
        tenant_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(
            BudgetCarryover, session, tenant_id, audit_context=audit_context
        )

    async def latest_before(
        self, category_id: int, target_period_start: date
    ) -> Optional[BudgetCarryover]:
        stmt = (
            select(BudgetCarryover)
            .where(
                BudgetCarryover.tenant_id == self._tenant_id,
                BudgetCarryover.category_id == category_id,
                BudgetCarryover.period_start < target_period_start,
                BudgetCarryover.deleted_at.is_(None),
            )
            .order_by(BudgetCarryover.period_start.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def bulk_upsert(self, rows: list[dict[str, object]]) -> None:
        if not rows:
            return

        tenant_rows = []
        for row in rows:
            tenant_row = dict(row)
            tenant_row["tenant_id"] = self._tenant_id
            tenant_rows.append(tenant_row)

        stmt = pg_insert(BudgetCarryover).values(tenant_rows)
        stmt = stmt.on_conflict_do_update(
            index_elements=["tenant_id", "category_id", "period_start"],
            set_={
                "accumulated": stmt.excluded.accumulated,
                "computed_at": func.now(),
                "deleted_at": None,
            },
        )
        await self._session.execute(stmt)
        await self._session.flush()

    async def delete_from_period(
        self, category_id: int, from_period_start: date
    ) -> int:
        stmt = delete(BudgetCarryover).where(
            BudgetCarryover.tenant_id == self._tenant_id,
            BudgetCarryover.category_id == category_id,
            BudgetCarryover.period_start >= from_period_start,
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]

    async def delete_before_period(
        self, category_id: int, before_period_start: date
    ) -> int:
        """Delete snapshots strictly before ``before_period_start``.

        Used during rebuild to drop stale rows that fell behind the
        category's current ``rollover_start_month``.
        """
        stmt = delete(BudgetCarryover).where(
            BudgetCarryover.tenant_id == self._tenant_id,
            BudgetCarryover.category_id == category_id,
            BudgetCarryover.period_start < before_period_start,
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]

    async def delete_all_for_category(self, category_id: int) -> int:
        stmt = delete(BudgetCarryover).where(
            BudgetCarryover.tenant_id == self._tenant_id,
            BudgetCarryover.category_id == category_id,
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]

    async def delete_all_for_categories(self, category_ids: list[int]) -> int:
        if not category_ids:
            return 0

        stmt = delete(BudgetCarryover).where(
            BudgetCarryover.tenant_id == self._tenant_id,
            BudgetCarryover.category_id.in_(category_ids),
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]

    async def delete_all_for_tenant(self) -> int:
        stmt = delete(BudgetCarryover).where(
            BudgetCarryover.tenant_id == self._tenant_id
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]

    async def sum_accumulated_for_categories_at_period(
        self, category_ids: list[int], period_start: date
    ) -> float:
        """Return ``SUM(accumulated)`` for given categories at a single period."""
        if not category_ids:
            return 0.0
        stmt = select(func.coalesce(func.sum(BudgetCarryover.accumulated), 0)).where(
            BudgetCarryover.tenant_id == self._tenant_id,
            BudgetCarryover.category_id.in_(category_ids),
            BudgetCarryover.period_start == period_start,
            BudgetCarryover.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return float(result.scalar() or 0)


class BudgetPoolBalanceRepository(TenantableRepository[BudgetPoolBalance]):
    """Repository for tenant-wide general-pool ledger snapshots."""

    __audit_skip__ = True

    def __init__(
        self,
        session: AsyncSession,
        tenant_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(
            BudgetPoolBalance, session, tenant_id, audit_context=audit_context
        )

    async def latest_before(
        self, target_period_start: date
    ) -> Optional[BudgetPoolBalance]:
        stmt = (
            select(BudgetPoolBalance)
            .where(
                BudgetPoolBalance.tenant_id == self._tenant_id,
                BudgetPoolBalance.period_start < target_period_start,
                BudgetPoolBalance.deleted_at.is_(None),
            )
            .order_by(BudgetPoolBalance.period_start.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def find_for_period(self, period_start: date) -> Optional[BudgetPoolBalance]:
        stmt = select(BudgetPoolBalance).where(
            BudgetPoolBalance.tenant_id == self._tenant_id,
            BudgetPoolBalance.period_start == period_start,
            BudgetPoolBalance.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def bulk_upsert(self, rows: list[dict[str, object]]) -> None:
        if not rows:
            return

        tenant_rows = []
        for row in rows:
            tenant_row = dict(row)
            tenant_row["tenant_id"] = self._tenant_id
            tenant_rows.append(tenant_row)

        stmt = pg_insert(BudgetPoolBalance).values(tenant_rows)
        stmt = stmt.on_conflict_do_update(
            index_elements=["tenant_id", "period_start"],
            set_={
                "deposits": stmt.excluded.deposits,
                "withdrawals": stmt.excluded.withdrawals,
                "carryover_in": stmt.excluded.carryover_in,
                "carryover_out": stmt.excluded.carryover_out,
                "computed_at": func.now(),
                "deleted_at": None,
            },
        )
        await self._session.execute(stmt)
        await self._session.flush()

    async def delete_from_period(self, from_period_start: date) -> int:
        stmt = delete(BudgetPoolBalance).where(
            BudgetPoolBalance.tenant_id == self._tenant_id,
            BudgetPoolBalance.period_start >= from_period_start,
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]

    async def delete_all_for_tenant(self) -> int:
        stmt = delete(BudgetPoolBalance).where(
            BudgetPoolBalance.tenant_id == self._tenant_id
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]
