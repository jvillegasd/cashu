"""Transaction domain repository."""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import case, func, literal, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from src.category.models import Category, CategoryGroup
from src.exceptions import NotFound
from src.exchange_rate.models import ExchangeRate
from src.tenant.repositories import TenantableRepository
from src.transaction.models import Transaction

if TYPE_CHECKING:
    from src.audit.context import AuditContext


@dataclass
class PeriodAggregation:
    """Pre-aggregated totals for a month's transactions."""

    income: float
    expense_recurring: float
    expense_other: float


@dataclass
class GroupAggregation:
    """Expense total for a single category group."""

    group_name: str
    total: float


@dataclass
class BreakdownGroupRow:
    """Per-group aggregation with income/expense split for breakdown."""

    group_name: str
    income: float
    expense: float
    category_ids: list[int]


def _converted_amount_expr(primary_currency: str):
    """Build a SQL expression for currency-converted transaction amount.

    Branches on ``Transaction.currency == primary_currency`` rather than
    on whether ``exchange_rate_value`` is null, so that a later change to
    the user's primary currency correctly converts all past transactions
    using their stored source rate.

    * Same-currency transactions → raw amount (no conversion).
    * Foreign-currency transactions → convert via
      ``amount * (er_primary.rate / transaction.exchange_rate_value)``.

    If ``exchange_rate_value`` is null (transaction created on a day
    the rate table was incomplete) or ``ExchangeRate.rate`` is null
    (primary currency has no row for the transaction's date), the
    division short-circuits to NULL, which ``SUM()`` silently skips.
    This mirrors the frontend ``accounts-overview.tsx`` behavior of
    excluding unconvertible rows from totals instead of mixing native
    amounts, and serves as defense-in-depth against provider outages.
    """
    return case(
        (
            Transaction.currency == primary_currency,
            Transaction.amount,
        ),
        else_=(
            Transaction.amount * (ExchangeRate.rate / Transaction.exchange_rate_value)
        ),
    )


class TransactionRepository(TenantableRepository[Transaction]):
    def __init__(
        self,
        session: AsyncSession,
        tenant_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(Transaction, session, tenant_id, audit_context=audit_context)

    async def lock_for_update(self, transaction_id: int) -> None:
        """Acquire a row-level lock on a transaction within the current UoW.

        Used by child-row write paths (e.g. attachment uploads) that need
        to enforce a per-transaction invariant against concurrent writers
        — the classic TOCTOU is a count-then-insert where two requests
        both observe the same pre-insert sibling count and push the
        total past a limit.

        Holds ``SELECT ... FOR UPDATE`` on the parent row for the
        duration of the enclosing transaction so any other request
        wanting to write children to the same transaction serializes
        behind us. The lock releases automatically on commit/rollback.

        Raises :class:`NotFound` if the transaction does not exist or
        has been soft-deleted, so callers can treat this as both an
        existence check and a lock acquisition in one round trip.
        """
        stmt = (
            select(Transaction.id)
            .where(
                Transaction.id == transaction_id,
                Transaction.tenant_id == self._tenant_id,
                Transaction.deleted_at.is_(None),
            )
            .with_for_update()
        )
        result = await self._session.execute(stmt)
        if result.scalar_one_or_none() is None:
            raise NotFound()

    async def sum_by_categories_in_month(
        self, month: date, category_ids: list[int], primary_currency: str = "USD"
    ) -> dict[int, float]:
        """Sum transaction amounts per category for a given month.

        When primary_currency is set, amounts are converted using stored
        exchange rates. Returns a dict mapping category_id to the total.
        Categories with no transactions are omitted from the result.
        """
        if not category_ids:
            return {}

        month_start, month_end = self._month_range(month)
        amount_expr = _converted_amount_expr(primary_currency)

        stmt = select(
            Transaction.category_id,
            func.coalesce(func.sum(amount_expr), 0).label("total"),
        ).select_from(Transaction)

        stmt = stmt.outerjoin(
            ExchangeRate,
            (ExchangeRate.currency == primary_currency)
            & (ExchangeRate.date == Transaction.date)
            & (ExchangeRate.deleted_at.is_(None)),
        )

        stmt = stmt.where(
            Transaction.category_id.in_(category_ids),
            Transaction.date >= month_start,
            Transaction.date <= month_end,
            Transaction.tenant_id == self._tenant_id,
            Transaction.deleted_at.is_(None),
        ).group_by(Transaction.category_id)

        result = await self._session.execute(stmt)
        return {row.category_id: float(row.total) for row in result.all()}

    async def sum_by_categories_in_month_split(
        self, month: date, category_ids: list[int], primary_currency: str = "USD"
    ) -> tuple[dict[int, float], dict[int, float]]:
        """Sum transaction amounts per category for a month, split by recurring vs other.

        When primary_currency is set, amounts are converted using stored exchange rates.
        Returns (recurring_activity, other_activity) dicts mapping category_id to total.
        """
        if not category_ids:
            return {}, {}

        month_start, month_end = self._month_range(month)
        amount_expr = _converted_amount_expr(primary_currency)

        base_where = [
            Transaction.category_id.in_(category_ids),
            Transaction.date >= month_start,
            Transaction.date <= month_end,
            Transaction.tenant_id == self._tenant_id,
            Transaction.deleted_at.is_(None),
        ]

        def _build_stmt(extra_filter):
            stmt = select(
                Transaction.category_id,
                func.coalesce(func.sum(amount_expr), 0).label("total"),
            ).select_from(Transaction)
            stmt = stmt.outerjoin(
                ExchangeRate,
                (ExchangeRate.currency == primary_currency)
                & (ExchangeRate.date == Transaction.date)
                & (ExchangeRate.deleted_at.is_(None)),
            )
            return stmt.where(*base_where, extra_filter).group_by(
                Transaction.category_id
            )

        recurring_stmt = _build_stmt(Transaction.recurrent_id.isnot(None))
        other_stmt = _build_stmt(Transaction.recurrent_id.is_(None))

        recurring_result = await self._session.execute(recurring_stmt)
        other_result = await self._session.execute(other_stmt)

        recurring = {
            row.category_id: float(row.total) for row in recurring_result.all()
        }
        other = {row.category_id: float(row.total) for row in other_result.all()}
        return recurring, other

    async def sum_by_categories_in_range(
        self,
        start_date: date,
        end_date: date,
        category_ids: list[int],
        primary_currency: str = "USD",
    ) -> dict[int, float]:
        """Sum transaction amounts per category for an explicit date range.

        Like ``sum_by_categories_in_month`` but accepts arbitrary
        ``(start_date, end_date)`` boundaries instead of a calendar month.
        """
        if not category_ids:
            return {}

        amount_expr = _converted_amount_expr(primary_currency)

        stmt = select(
            Transaction.category_id,
            func.coalesce(func.sum(amount_expr), 0).label("total"),
        ).select_from(Transaction)

        stmt = stmt.outerjoin(
            ExchangeRate,
            (ExchangeRate.currency == primary_currency)
            & (ExchangeRate.date == Transaction.date)
            & (ExchangeRate.deleted_at.is_(None)),
        )

        stmt = stmt.where(
            Transaction.category_id.in_(category_ids),
            Transaction.date >= start_date,
            Transaction.date <= end_date,
            Transaction.tenant_id == self._tenant_id,
            Transaction.deleted_at.is_(None),
        ).group_by(Transaction.category_id)

        result = await self._session.execute(stmt)
        return {row.category_id: float(row.total) for row in result.all()}

    async def sum_by_categories_in_range_split(
        self,
        start_date: date,
        end_date: date,
        category_ids: list[int],
        primary_currency: str = "USD",
    ) -> tuple[dict[int, float], dict[int, float]]:
        """Sum transaction amounts per category for a date range, split by recurring vs other.

        Like ``sum_by_categories_in_month_split`` but accepts arbitrary
        ``(start_date, end_date)`` boundaries instead of a calendar month.
        """
        if not category_ids:
            return {}, {}

        amount_expr = _converted_amount_expr(primary_currency)

        base_where = [
            Transaction.category_id.in_(category_ids),
            Transaction.date >= start_date,
            Transaction.date <= end_date,
            Transaction.tenant_id == self._tenant_id,
            Transaction.deleted_at.is_(None),
        ]

        def _build_stmt(extra_filter):
            stmt = select(
                Transaction.category_id,
                func.coalesce(func.sum(amount_expr), 0).label("total"),
            ).select_from(Transaction)
            stmt = stmt.outerjoin(
                ExchangeRate,
                (ExchangeRate.currency == primary_currency)
                & (ExchangeRate.date == Transaction.date)
                & (ExchangeRate.deleted_at.is_(None)),
            )
            return stmt.where(*base_where, extra_filter).group_by(
                Transaction.category_id
            )

        recurring_stmt = _build_stmt(Transaction.recurrent_id.isnot(None))
        other_stmt = _build_stmt(Transaction.recurrent_id.is_(None))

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

    async def aggregate_period_summary(
        self, start_date: date, end_date: date, primary_currency: str = "USD"
    ) -> tuple[PeriodAggregation, list[GroupAggregation]]:
        """Aggregate income/expense/recurring totals for a date range using SQL.

        When primary_currency is set, amounts are converted using stored exchange rates.
        Returns (totals, expense_groups) where expense_groups is a list of
        per-category-group expense totals for building the expenses_by_group breakdown.
        """
        amount_expr = _converted_amount_expr(primary_currency)

        # Build income detection: treat_as_income on category OR its group
        is_income = case(
            (
                (Category.treat_as_income.is_(True))
                | (CategoryGroup.treat_as_income.is_(True)),
                literal(True),
            ),
            else_=literal(False),
        )

        # Trackable = category not hidden AND group not hidden (or no group)
        is_hidden = (Category.hidden.is_(True)) | (
            (CategoryGroup.id.isnot(None)) & (CategoryGroup.hidden.is_(True))
        )

        stmt = (
            select(
                func.coalesce(
                    func.sum(case((is_income & ~is_hidden, amount_expr), else_=0)),
                    0,
                ).label("income"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                ~is_income
                                & ~is_hidden
                                & Transaction.recurrent_id.isnot(None),
                                amount_expr,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ).label("expense_recurring"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                ~is_income
                                & ~is_hidden
                                & Transaction.recurrent_id.is_(None),
                                amount_expr,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ).label("expense_other"),
            )
            .select_from(Transaction)
            .outerjoin(Category, Transaction.category_id == Category.id)
            .outerjoin(CategoryGroup, Category.category_group_id == CategoryGroup.id)
        )

        stmt = stmt.outerjoin(
            ExchangeRate,
            (ExchangeRate.currency == primary_currency)
            & (ExchangeRate.date == Transaction.date)
            & (ExchangeRate.deleted_at.is_(None)),
        )

        stmt = stmt.where(
            Transaction.date >= start_date,
            Transaction.date <= end_date,
            Transaction.tenant_id == self._tenant_id,
            Transaction.deleted_at.is_(None),
        )

        result = await self._session.execute(stmt)
        row = result.one()
        totals = PeriodAggregation(
            income=float(row.income),
            expense_recurring=float(row.expense_recurring),
            expense_other=float(row.expense_other),
        )

        # Expense by group (excluding income and hidden)
        group_name_expr = func.coalesce(CategoryGroup.name, literal("Uncategorized"))
        group_stmt = (
            select(
                group_name_expr.label("group_name"),
                func.sum(func.abs(amount_expr)).label("total"),
            )
            .select_from(Transaction)
            .outerjoin(Category, Transaction.category_id == Category.id)
            .outerjoin(CategoryGroup, Category.category_group_id == CategoryGroup.id)
        )

        group_stmt = group_stmt.outerjoin(
            ExchangeRate,
            (ExchangeRate.currency == primary_currency)
            & (ExchangeRate.date == Transaction.date)
            & (ExchangeRate.deleted_at.is_(None)),
        )

        group_stmt = group_stmt.where(
            Transaction.date >= start_date,
            Transaction.date <= end_date,
            Transaction.tenant_id == self._tenant_id,
            Transaction.deleted_at.is_(None),
            ~is_income,
            ~is_hidden,
        ).group_by(group_name_expr)

        group_result = await self._session.execute(group_stmt)
        groups = [
            GroupAggregation(group_name=r.group_name, total=float(r.total))
            for r in group_result.all()
        ]

        return totals, groups

    async def aggregate_spending_breakdown(
        self, start_date: date, end_date: date, primary_currency: str = "USD"
    ) -> list[BreakdownGroupRow]:
        """Aggregate per-group income and expense totals for breakdown view.

        When primary_currency is set, amounts are converted using stored exchange rates.
        Returns a list of BreakdownGroupRow with income/expense split per group.
        Also collects category_ids per group for budget lookup.
        """
        amount_expr = _converted_amount_expr(primary_currency)

        is_income = case(
            (
                (Category.treat_as_income.is_(True))
                | (CategoryGroup.treat_as_income.is_(True)),
                literal(True),
            ),
            else_=literal(False),
        )

        is_hidden = (Category.hidden.is_(True)) | (
            (CategoryGroup.id.isnot(None)) & (CategoryGroup.hidden.is_(True))
        )

        group_name_expr = case(
            (Category.id.is_(None), literal("Uncategorized")),
            (CategoryGroup.id.isnot(None), CategoryGroup.name),
            else_=Category.name,
        )

        stmt = (
            select(
                group_name_expr.label("group_name"),
                is_income.label("is_income_flag"),
                func.sum(amount_expr).label("total"),
                func.array_agg(func.distinct(Category.id)).label("category_ids"),
            )
            .select_from(Transaction)
            .outerjoin(Category, Transaction.category_id == Category.id)
            .outerjoin(CategoryGroup, Category.category_group_id == CategoryGroup.id)
        )

        stmt = stmt.outerjoin(
            ExchangeRate,
            (ExchangeRate.currency == primary_currency)
            & (ExchangeRate.date == Transaction.date)
            & (ExchangeRate.deleted_at.is_(None)),
        )

        stmt = stmt.where(
            Transaction.date >= start_date,
            Transaction.date <= end_date,
            Transaction.tenant_id == self._tenant_id,
            Transaction.deleted_at.is_(None),
            ~is_hidden,
        ).group_by(group_name_expr, is_income.label("is_income_flag"))

        result = await self._session.execute(stmt)
        rows = result.all()

        # Merge income and expense rows per group
        groups: dict[str, BreakdownGroupRow] = {}
        for r in rows:
            name = r.group_name
            if name not in groups:
                groups[name] = BreakdownGroupRow(
                    group_name=name, income=0, expense=0, category_ids=[]
                )
            cat_ids = [cid for cid in (r.category_ids or []) if cid is not None]
            for cid in cat_ids:
                if cid not in groups[name].category_ids:
                    groups[name].category_ids.append(cid)

            if r.is_income_flag:
                groups[name].income += float(r.total)
            else:
                groups[name].expense += abs(float(r.total))

        return list(groups.values())

    @staticmethod
    def _month_range(month: date) -> tuple[date, date]:
        last_day = monthrange(month.year, month.month)[1]
        return date(month.year, month.month, 1), date(month.year, month.month, last_day)
