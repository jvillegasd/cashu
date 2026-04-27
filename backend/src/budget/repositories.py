"""Budget domain repositories."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import delete, func, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from src.budget.models import (
    Budget,
    BudgetCategory,
    BudgetCategoryAllocation,
    BudgetPeriod,
)
from src.category.models import Category
from src.exceptions import NotFound
from src.pagination import PaginationParams, PaginationResult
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

    async def get_active(self) -> Budget | None:
        stmt = select(Budget).where(
            Budget.tenant_id == self._tenant_id,
            Budget.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()


class BudgetCategoryRepository(BaseRepository[BudgetCategory]):
    def __init__(
        self,
        session: AsyncSession,
        tenant_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(BudgetCategory, session, audit_context=audit_context)
        self._tenant_id = tenant_id

    def _tenant_budget_ids(self):
        return select(Budget.id).where(
            Budget.tenant_id == self._tenant_id,
            Budget.deleted_at.is_(None),
        )

    async def get_by_id(self, id: int) -> BudgetCategory:
        stmt = (
            select(BudgetCategory)
            .join(Budget)
            .where(
                BudgetCategory.id == id,
                BudgetCategory.deleted_at.is_(None),
                Budget.tenant_id == self._tenant_id,
                Budget.deleted_at.is_(None),
            )
            .options(selectinload(BudgetCategory.category))
        )
        result = await self._session.execute(stmt)
        item = result.scalar_one_or_none()
        if item is None:
            raise NotFound()
        return item

    async def create(self, **kwargs) -> BudgetCategory:
        stmt = select(Budget.id).where(
            Budget.id == kwargs["budget_id"],
            Budget.tenant_id == self._tenant_id,
            Budget.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        if result.scalar_one_or_none() is None:
            raise NotFound()
        return await super().create(**kwargs)

    async def find_by_budget_and_category(
        self, budget_id: int, category_id: int
    ) -> BudgetCategory | None:
        stmt = (
            select(BudgetCategory)
            .join(Budget)
            .where(
                BudgetCategory.budget_id == budget_id,
                BudgetCategory.category_id == category_id,
                BudgetCategory.deleted_at.is_(None),
                Budget.tenant_id == self._tenant_id,
                Budget.deleted_at.is_(None),
            )
            .options(selectinload(BudgetCategory.category))
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_budget(
        self, budget_id: int, *, active_only: bool = True
    ) -> list[BudgetCategory]:
        conditions = [
            BudgetCategory.budget_id == budget_id,
            BudgetCategory.deleted_at.is_(None),
        ]
        if active_only:
            conditions.append(BudgetCategory.is_active.is_(True))
        stmt = (
            select(BudgetCategory)
            .join(Budget)
            .where(
                *conditions,
                Budget.tenant_id == self._tenant_id,
                Budget.deleted_at.is_(None),
            )
            .options(
                selectinload(BudgetCategory.category).selectinload(
                    Category.category_group
                )
            )
            .order_by(BudgetCategory.display_order.asc(), BudgetCategory.id.asc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def bulk_insert_missing(self, rows: list[dict[str, object]]) -> None:
        """Insert budget_category rows idempotently.

        Skips rows where ``(budget_id, category_id)`` already maps to a
        non-deleted row, so two concurrent materializations cannot both
        trip the unique partial index.
        """
        if not rows:
            return
        stmt = pg_insert(BudgetCategory).values(rows)
        stmt = stmt.on_conflict_do_nothing(
            index_elements=["budget_id", "category_id"],
            index_where=BudgetCategory.deleted_at.is_(None),
        )
        await self._session.execute(stmt)
        await self._session.flush()

    async def list_by_category_ids(
        self, budget_id: int, category_ids: list[int]
    ) -> list[BudgetCategory]:
        if not category_ids:
            return []
        stmt = select(BudgetCategory).where(
            BudgetCategory.budget_id == budget_id,
            BudgetCategory.category_id.in_(category_ids),
            BudgetCategory.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def find_all(
        self,
        filters: list[QueryFilter] | None = None,
        pagination: PaginationParams | None = None,
        sort_by: str | None = None,
        sort_order: str = "desc",
        include_deleted: bool = False,
    ) -> PaginationResult[BudgetCategory]:
        stmt = (
            select(BudgetCategory)
            .join(Budget)
            .where(Budget.tenant_id == self._tenant_id, Budget.deleted_at.is_(None))
        )
        if not include_deleted:
            stmt = stmt.where(BudgetCategory.deleted_at.is_(None))
        result = await self._session.execute(stmt)
        items = list(result.scalars().all())
        return PaginationResult(
            items=items, total=len(items), page=1, page_size=len(items)
        )

    async def hard_delete_all(self) -> int:
        stmt = delete(BudgetCategory).where(
            BudgetCategory.budget_id.in_(self._tenant_budget_ids())
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount


class BudgetPeriodRepository(BaseRepository[BudgetPeriod]):
    def __init__(
        self,
        session: AsyncSession,
        tenant_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(BudgetPeriod, session, audit_context=audit_context)
        self._tenant_id = tenant_id

    def _tenant_budget_ids(self):
        return select(Budget.id).where(
            Budget.tenant_id == self._tenant_id,
            Budget.deleted_at.is_(None),
        )

    async def get_by_id(self, id: int) -> BudgetPeriod:
        stmt = (
            select(BudgetPeriod)
            .join(Budget)
            .where(
                BudgetPeriod.id == id,
                BudgetPeriod.deleted_at.is_(None),
                Budget.tenant_id == self._tenant_id,
                Budget.deleted_at.is_(None),
            )
        )
        result = await self._session.execute(stmt)
        item = result.scalar_one_or_none()
        if item is None:
            raise NotFound()
        return item

    async def find_by_start(
        self, budget_id: int, period_start: date
    ) -> BudgetPeriod | None:
        stmt = (
            select(BudgetPeriod)
            .join(Budget)
            .where(
                BudgetPeriod.budget_id == budget_id,
                BudgetPeriod.period_start == period_start,
                BudgetPeriod.deleted_at.is_(None),
                Budget.tenant_id == self._tenant_id,
                Budget.deleted_at.is_(None),
            )
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def find_covering(
        self, budget_id: int, target_date: date
    ) -> BudgetPeriod | None:
        stmt = (
            select(BudgetPeriod)
            .join(Budget)
            .where(
                BudgetPeriod.budget_id == budget_id,
                BudgetPeriod.period_start <= target_date,
                BudgetPeriod.period_end >= target_date,
                BudgetPeriod.deleted_at.is_(None),
                Budget.tenant_id == self._tenant_id,
                Budget.deleted_at.is_(None),
            )
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_budget(
        self,
        budget_id: int,
        *,
        start: date | None = None,
        end: date | None = None,
    ) -> list[BudgetPeriod]:
        conditions = [
            BudgetPeriod.budget_id == budget_id,
            BudgetPeriod.deleted_at.is_(None),
            Budget.tenant_id == self._tenant_id,
            Budget.deleted_at.is_(None),
        ]
        if start is not None:
            conditions.append(BudgetPeriod.period_end >= start)
        if end is not None:
            conditions.append(BudgetPeriod.period_start <= end)
        stmt = (
            select(BudgetPeriod)
            .join(Budget)
            .where(*conditions)
            .order_by(BudgetPeriod.period_start.asc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def list_after(
        self, budget_id: int, period_start: date
    ) -> list[BudgetPeriod]:
        stmt = (
            select(BudgetPeriod)
            .join(Budget)
            .where(
                BudgetPeriod.budget_id == budget_id,
                BudgetPeriod.period_start > period_start,
                BudgetPeriod.deleted_at.is_(None),
                Budget.tenant_id == self._tenant_id,
                Budget.deleted_at.is_(None),
            )
            .order_by(BudgetPeriod.period_start.asc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def insert_if_missing(
        self, budget_id: int, period_start: date, period_end: date
    ) -> BudgetPeriod:
        """Insert a period idempotently and return the resulting row.

        Two requests racing on the same (budget_id, period_start) both get
        the same row instead of one tripping the unique partial index.
        """
        stmt = (
            pg_insert(BudgetPeriod)
            .values(
                budget_id=budget_id,
                period_start=period_start,
                period_end=period_end,
            )
            .on_conflict_do_nothing(
                index_elements=["budget_id", "period_start"],
                index_where=BudgetPeriod.deleted_at.is_(None),
            )
        )
        await self._session.execute(stmt)
        await self._session.flush()
        period = await self.find_by_start(budget_id, period_start)
        if period is None:
            raise NotFound()
        return period

    async def previous_period(
        self, budget_id: int, period_start: date
    ) -> BudgetPeriod | None:
        stmt = (
            select(BudgetPeriod)
            .join(Budget)
            .where(
                BudgetPeriod.budget_id == budget_id,
                BudgetPeriod.period_start < period_start,
                BudgetPeriod.deleted_at.is_(None),
                Budget.tenant_id == self._tenant_id,
                Budget.deleted_at.is_(None),
            )
            .order_by(BudgetPeriod.period_start.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def delete_future_empty(self, budget_id: int, from_date: date) -> int:
        empty_period_ids = (
            select(BudgetPeriod.id)
            .join(Budget, BudgetPeriod.budget_id == Budget.id)
            .outerjoin(BudgetCategoryAllocation)
            .where(
                BudgetPeriod.budget_id == budget_id,
                BudgetPeriod.period_start >= from_date,
                BudgetPeriod.deleted_at.is_(None),
                Budget.tenant_id == self._tenant_id,
                Budget.deleted_at.is_(None),
            )
            .group_by(BudgetPeriod.id)
            .having(
                func.coalesce(func.sum(BudgetCategoryAllocation.budgeted), 0) == 0,
                func.coalesce(func.sum(BudgetCategoryAllocation.activity), 0) == 0,
                func.coalesce(func.sum(BudgetCategoryAllocation.carryover_in), 0) == 0,
            )
        )
        stmt = (
            update(BudgetPeriod)
            .where(BudgetPeriod.id.in_(empty_period_ids))
            .values(deleted_at=func.now())
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount

    async def hard_delete_all(self) -> int:
        stmt = delete(BudgetPeriod).where(
            BudgetPeriod.budget_id.in_(self._tenant_budget_ids())
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount


class BudgetCategoryAllocationRepository(BaseRepository[BudgetCategoryAllocation]):
    def __init__(
        self,
        session: AsyncSession,
        tenant_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(BudgetCategoryAllocation, session, audit_context=audit_context)
        self._tenant_id = tenant_id

    def _tenant_period_ids(self):
        return (
            select(BudgetPeriod.id)
            .join(Budget)
            .where(Budget.tenant_id == self._tenant_id, Budget.deleted_at.is_(None))
        )

    async def get_by_id(self, id: int) -> BudgetCategoryAllocation:
        stmt = (
            select(BudgetCategoryAllocation)
            .join(BudgetPeriod)
            .join(Budget)
            .where(
                BudgetCategoryAllocation.id == id,
                BudgetCategoryAllocation.deleted_at.is_(None),
                BudgetPeriod.deleted_at.is_(None),
                Budget.tenant_id == self._tenant_id,
                Budget.deleted_at.is_(None),
            )
            .options(
                selectinload(BudgetCategoryAllocation.budget_category).selectinload(
                    BudgetCategory.category
                ),
                selectinload(BudgetCategoryAllocation.budget_period),
            )
        )
        result = await self._session.execute(stmt)
        item = result.scalar_one_or_none()
        if item is None:
            raise NotFound()
        return item

    async def find_for_period_and_category(
        self,
        budget_period_id: int,
        budget_category_id: int,
        *,
        for_update: bool = False,
    ) -> BudgetCategoryAllocation | None:
        stmt = select(BudgetCategoryAllocation).where(
            BudgetCategoryAllocation.budget_period_id == budget_period_id,
            BudgetCategoryAllocation.budget_category_id == budget_category_id,
            BudgetCategoryAllocation.deleted_at.is_(None),
        )
        if for_update:
            stmt = stmt.with_for_update()
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_period(
        self, budget_period_id: int
    ) -> list[BudgetCategoryAllocation]:
        stmt = (
            select(BudgetCategoryAllocation)
            .join(BudgetCategory)
            .where(
                BudgetCategoryAllocation.budget_period_id == budget_period_id,
                BudgetCategoryAllocation.deleted_at.is_(None),
                BudgetCategory.deleted_at.is_(None),
            )
            .options(
                selectinload(BudgetCategoryAllocation.budget_category)
                .selectinload(BudgetCategory.category)
                .selectinload(Category.category_group),
                selectinload(BudgetCategoryAllocation.budget_period),
            )
            .order_by(BudgetCategory.display_order.asc(), BudgetCategory.id.asc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def list_for_budget_category(
        self, budget_category_id: int
    ) -> list[BudgetCategoryAllocation]:
        stmt = (
            select(BudgetCategoryAllocation)
            .join(BudgetPeriod)
            .where(
                BudgetCategoryAllocation.budget_category_id == budget_category_id,
                BudgetCategoryAllocation.deleted_at.is_(None),
                BudgetPeriod.deleted_at.is_(None),
            )
            .options(selectinload(BudgetCategoryAllocation.budget_period))
            .order_by(BudgetPeriod.period_start.asc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def next_for_category(
        self, budget_category_id: int, after_period_start: date
    ) -> list[BudgetCategoryAllocation]:
        stmt = (
            select(BudgetCategoryAllocation)
            .join(BudgetPeriod)
            .where(
                BudgetCategoryAllocation.budget_category_id == budget_category_id,
                BudgetCategoryAllocation.deleted_at.is_(None),
                BudgetPeriod.period_start > after_period_start,
                BudgetPeriod.deleted_at.is_(None),
            )
            .options(selectinload(BudgetCategoryAllocation.budget_period))
            .order_by(BudgetPeriod.period_start.asc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_budgeted_by_category(self, period_start: date) -> dict[int, float]:
        stmt = (
            select(BudgetCategory.category_id, BudgetCategoryAllocation.budgeted)
            .join(
                BudgetPeriod,
                BudgetCategoryAllocation.budget_period_id == BudgetPeriod.id,
            )
            .join(
                BudgetCategory,
                BudgetCategoryAllocation.budget_category_id == BudgetCategory.id,
            )
            .join(Budget, BudgetPeriod.budget_id == Budget.id)
            .where(
                Budget.tenant_id == self._tenant_id,
                Budget.deleted_at.is_(None),
                BudgetPeriod.period_start == period_start,
                BudgetPeriod.deleted_at.is_(None),
                BudgetCategory.deleted_at.is_(None),
                BudgetCategoryAllocation.deleted_at.is_(None),
            )
        )
        result = await self._session.execute(stmt)
        return {row.category_id: float(row.budgeted) for row in result.all()}

    async def get_ids_by_category(self, period_start: date) -> dict[int, int]:
        stmt = (
            select(BudgetCategory.category_id, BudgetCategoryAllocation.id)
            .join(
                BudgetPeriod,
                BudgetCategoryAllocation.budget_period_id == BudgetPeriod.id,
            )
            .join(
                BudgetCategory,
                BudgetCategoryAllocation.budget_category_id == BudgetCategory.id,
            )
            .join(Budget, BudgetPeriod.budget_id == Budget.id)
            .where(
                Budget.tenant_id == self._tenant_id,
                Budget.deleted_at.is_(None),
                BudgetPeriod.period_start == period_start,
                BudgetPeriod.deleted_at.is_(None),
                BudgetCategory.deleted_at.is_(None),
                BudgetCategoryAllocation.deleted_at.is_(None),
            )
        )
        result = await self._session.execute(stmt)
        return {row.category_id: row.id for row in result.all()}

    async def increment_activity(
        self, allocation_id: int, amount: Decimal, *, is_recurring: bool
    ) -> BudgetCategoryAllocation:
        values = {
            "activity": BudgetCategoryAllocation.activity + amount,
            "recurring_activity" if is_recurring else "other_activity": (
                BudgetCategoryAllocation.recurring_activity + amount
                if is_recurring
                else BudgetCategoryAllocation.other_activity + amount
            ),
        }
        stmt = (
            update(BudgetCategoryAllocation)
            .where(BudgetCategoryAllocation.id == allocation_id)
            .values(**values)
            .returning(BudgetCategoryAllocation)
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.scalar_one()

    async def reset_activity_for_period(
        self,
        budget_period_id: int,
        totals: dict[int, tuple[Decimal, Decimal]],
    ) -> None:
        stmt = (
            update(BudgetCategoryAllocation)
            .where(
                BudgetCategoryAllocation.budget_period_id == budget_period_id,
                BudgetCategoryAllocation.deleted_at.is_(None),
            )
            .values(activity=0, recurring_activity=0, other_activity=0)
        )
        await self._session.execute(stmt)
        for budget_category_id, (recurring, other) in totals.items():
            await self._session.execute(
                update(BudgetCategoryAllocation)
                .where(
                    BudgetCategoryAllocation.budget_period_id == budget_period_id,
                    BudgetCategoryAllocation.budget_category_id == budget_category_id,
                    BudgetCategoryAllocation.deleted_at.is_(None),
                )
                .values(
                    activity=recurring + other,
                    recurring_activity=recurring,
                    other_activity=other,
                )
            )
        await self._session.flush()

    async def bulk_insert_missing(self, rows: list[dict[str, object]]) -> None:
        if not rows:
            return
        stmt = pg_insert(BudgetCategoryAllocation).values(rows)
        stmt = stmt.on_conflict_do_nothing(
            index_elements=["budget_period_id", "budget_category_id"],
            index_where=BudgetCategoryAllocation.deleted_at.is_(None),
        )
        await self._session.execute(stmt)
        await self._session.flush()

    async def bulk_materialize_window(self, budget_id: int) -> int:
        """Insert any missing ``(budget_period, budget_category)`` allocation
        rows for ``budget_id`` in a single SQL statement.

        New rows land with the column default ``carryover_in = 0``. The cron
        path (``materialize_window_sql``) follows up with
        ``propagate_carryover_forward`` for each rollover-enabled
        ``budget_category`` to walk the chain and stamp the correct
        carryover. We deliberately do *not* compute carryover inside the SQL
        — a single CTE+LAG would only propagate one period deep before
        running into the frozen pre-INSERT snapshot, leaving a chain hole
        that ``propagate_carryover_forward``'s early-break would then
        misinterpret as "already converged."

        Returns the number of allocation rows inserted."""
        stmt = text(
            """
            INSERT INTO budget_category_allocation (
                budget_period_id, budget_category_id
            )
            SELECT bp.id, bc.id
            FROM budget_period bp
            CROSS JOIN budget_category bc
            WHERE bp.budget_id = :budget_id
              AND bp.deleted_at IS NULL
              AND bc.budget_id = :budget_id
              AND bc.deleted_at IS NULL
              AND bc.is_active = true
            ON CONFLICT (budget_period_id, budget_category_id)
                WHERE deleted_at IS NULL DO NOTHING
            """
        )
        result = await self._session.execute(stmt, {"budget_id": budget_id})
        await self._session.flush()
        return result.rowcount or 0

    async def find_all(
        self,
        filters: list[QueryFilter] | None = None,
        pagination: PaginationParams | None = None,
        sort_by: str | None = None,
        sort_order: str = "desc",
        include_deleted: bool = False,
    ) -> PaginationResult[BudgetCategoryAllocation]:
        stmt = (
            select(BudgetCategoryAllocation)
            .join(BudgetPeriod)
            .join(Budget)
            .where(Budget.tenant_id == self._tenant_id, Budget.deleted_at.is_(None))
            .options(
                selectinload(BudgetCategoryAllocation.budget_category).selectinload(
                    BudgetCategory.category
                ),
                selectinload(BudgetCategoryAllocation.budget_period),
            )
        )
        if not include_deleted:
            stmt = stmt.where(BudgetCategoryAllocation.deleted_at.is_(None))
        result = await self._session.execute(stmt)
        items = list(result.scalars().all())
        return PaginationResult(
            items=items, total=len(items), page=1, page_size=len(items)
        )

    async def hard_delete_all(self) -> int:
        stmt = delete(BudgetCategoryAllocation).where(
            BudgetCategoryAllocation.budget_period_id.in_(self._tenant_period_ids())
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount
