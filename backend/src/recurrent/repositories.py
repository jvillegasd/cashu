"""Recurrent transaction domain repository."""

from datetime import date, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import case, delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from src.category.models import Category, CategoryGroup
from src.recurrent.models import RecurrentPayment, RecurrentTransaction
from src.tenant.repositories import TenantableRepository
from src.transaction.models import Transaction

if TYPE_CHECKING:
    from src.audit.context import AuditContext


def _not_hidden() -> list[Any]:
    """Conditions to exclude hidden categories and category groups."""
    return [
        or_(Category.hidden.is_(False), Category.hidden.is_(None)),
        or_(CategoryGroup.hidden.is_(False), CategoryGroup.hidden.is_(None)),
    ]


def _not_expired(today: date) -> list[Any]:
    """Condition to exclude recurrent items past their end_date."""
    return [
        or_(
            RecurrentTransaction.end_date.is_(None),
            RecurrentTransaction.end_date >= today,
        ),
    ]


def _month_range(ref: date) -> tuple[date, date]:
    """Return first and last day of the given month."""
    first = ref.replace(day=1)
    if ref.month == 12:
        last = ref.replace(year=ref.year + 1, month=1, day=1) - timedelta(days=1)
    else:
        last = ref.replace(month=ref.month + 1, day=1) - timedelta(days=1)
    return first, last


class RecurrentTransactionRepository(TenantableRepository[RecurrentTransaction]):
    def __init__(
        self,
        session: AsyncSession,
        tenant_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(
            RecurrentTransaction, session, tenant_id, audit_context=audit_context
        )

    async def get_monthly_burn(self) -> dict[str, Decimal]:
        """Return total recurring expenses and income for active, visible items."""
        today = date.today()
        is_income = case(
            (Category.treat_as_income.is_(True), True),
            (CategoryGroup.treat_as_income.is_(True), True),
            else_=False,
        )

        stmt = (
            select(
                func.coalesce(
                    func.sum(
                        case(
                            (is_income, RecurrentTransaction.expected_amount),
                            else_=Decimal(0),
                        )
                    ),
                    Decimal(0),
                ).label("total_income"),
                func.coalesce(
                    func.sum(
                        case(
                            (~is_income, RecurrentTransaction.expected_amount),
                            else_=Decimal(0),
                        )
                    ),
                    Decimal(0),
                ).label("total_expenses"),
            )
            .outerjoin(Category, RecurrentTransaction.category_id == Category.id)
            .outerjoin(CategoryGroup, Category.category_group_id == CategoryGroup.id)
            .where(
                RecurrentTransaction.tenant_id == self._tenant_id,
                RecurrentTransaction.status == "active",
                RecurrentTransaction.deleted_at.is_(None),
                *_not_hidden(),
                *_not_expired(today),
            )
        )
        result = await self._session.execute(stmt)
        row = result.one()
        return {
            "total_income": row.total_income,
            "total_expenses": row.total_expenses,
        }

    async def get_recurring_expenses_for_month(self, month: date) -> Decimal:
        """Sum of actual recurring expense transactions paid in a given month."""
        first, last = _month_range(month)
        is_income = case(
            (Category.treat_as_income.is_(True), True),
            (CategoryGroup.treat_as_income.is_(True), True),
            else_=False,
        )
        stmt = (
            select(
                func.coalesce(
                    func.sum(func.abs(Transaction.amount)),
                    Decimal(0),
                )
            )
            .outerjoin(Category, Transaction.category_id == Category.id)
            .outerjoin(CategoryGroup, Category.category_group_id == CategoryGroup.id)
            .where(
                Transaction.tenant_id == self._tenant_id,
                Transaction.recurrent_id.isnot(None),
                Transaction.deleted_at.is_(None),
                Transaction.date >= first,
                Transaction.date <= last,
                ~is_income,
                *_not_hidden(),
            )
        )
        result = await self._session.execute(stmt)
        return result.scalar_one()  # type: ignore[no-any-return]

    async def get_projected_income(self) -> float:
        """Sum of abs(expected_amount) for active, visible, non-expired income recurrents."""
        today = date.today()
        is_income = case(
            (Category.treat_as_income.is_(True), True),
            (CategoryGroup.treat_as_income.is_(True), True),
            else_=False,
        )

        stmt = (
            select(
                func.coalesce(
                    func.sum(func.abs(RecurrentTransaction.expected_amount)),
                    Decimal(0),
                )
            )
            .outerjoin(Category, RecurrentTransaction.category_id == Category.id)
            .outerjoin(CategoryGroup, Category.category_group_id == CategoryGroup.id)
            .where(
                RecurrentTransaction.tenant_id == self._tenant_id,
                RecurrentTransaction.status == "active",
                RecurrentTransaction.deleted_at.is_(None),
                is_income,
                *_not_hidden(),
                *_not_expired(today),
            )
        )
        result = await self._session.execute(stmt)
        return float(result.scalar_one())

    async def find_active_visible(self) -> list[RecurrentTransaction]:
        """Return active, non-expired recurrents with visible categories.

        Filters in SQL: status=active, not soft-deleted, not expired,
        category not hidden, category group not hidden. Avoids loading
        hidden/expired rows that would be discarded in Python.
        """
        today = date.today()
        stmt = (
            select(RecurrentTransaction)
            .outerjoin(Category, RecurrentTransaction.category_id == Category.id)
            .outerjoin(CategoryGroup, Category.category_group_id == CategoryGroup.id)
            .where(
                RecurrentTransaction.tenant_id == self._tenant_id,
                RecurrentTransaction.status == "active",
                RecurrentTransaction.deleted_at.is_(None),
                *_not_expired(today),
                *_not_hidden(),
            )
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def count_by_account(self, account_id: int) -> int:
        """Count non-deleted recurrent items for an account."""
        stmt = select(func.count()).where(
            RecurrentTransaction.account_id == account_id,
            RecurrentTransaction.tenant_id == self._tenant_id,
            RecurrentTransaction.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one()

    async def bulk_update_account(
        self, old_account_id: int, new_account_id: int
    ) -> int:
        """Reassign all non-deleted recurrent items from one account to another."""
        stmt = (
            update(RecurrentTransaction)
            .where(
                RecurrentTransaction.account_id == old_account_id,
                RecurrentTransaction.tenant_id == self._tenant_id,
                RecurrentTransaction.deleted_at.is_(None),
            )
            .values(account_id=new_account_id)
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]

    async def get_ids_by_account(self, account_id: int) -> list[int]:
        """Get all non-deleted recurrent transaction IDs for an account."""
        stmt = select(RecurrentTransaction.id).where(
            RecurrentTransaction.account_id == account_id,
            RecurrentTransaction.tenant_id == self._tenant_id,
            RecurrentTransaction.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())


class RecurrentPaymentRepository(TenantableRepository[RecurrentPayment]):
    def __init__(
        self,
        session: AsyncSession,
        tenant_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(
            RecurrentPayment, session, tenant_id, audit_context=audit_context
        )

    async def find_by_recurrent_ids_and_cycle(
        self,
        recurrent_ids: list[int],
        cycle_start: date,
        cycle_end: date,
    ) -> list[RecurrentPayment]:
        """Batch lookup: find all payments for given recurrent IDs within a cycle range."""
        if not recurrent_ids:
            return []
        stmt = select(RecurrentPayment).where(
            RecurrentPayment.recurrent_id.in_(recurrent_ids),
            RecurrentPayment.cycle_start >= cycle_start,
            RecurrentPayment.cycle_end <= cycle_end,
            RecurrentPayment.deleted_at.is_(None),
            RecurrentPayment.tenant_id == self._tenant_id,
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def find_one_by_cycle(
        self, recurrent_id: int, cycle_start: date
    ) -> RecurrentPayment | None:
        """Find a single payment record for a recurrent item in a specific cycle."""
        stmt = select(RecurrentPayment).where(
            RecurrentPayment.recurrent_id == recurrent_id,
            RecurrentPayment.cycle_start == cycle_start,
            RecurrentPayment.deleted_at.is_(None),
            RecurrentPayment.tenant_id == self._tenant_id,
        )
        result = await self._session.execute(stmt)
        return result.scalars().first()

    async def find_by_transaction_id(
        self, transaction_id: int
    ) -> RecurrentPayment | None:
        """Find payment record by linked transaction."""
        stmt = select(RecurrentPayment).where(
            RecurrentPayment.transaction_id == transaction_id,
            RecurrentPayment.deleted_at.is_(None),
            RecurrentPayment.tenant_id == self._tenant_id,
        )
        result = await self._session.execute(stmt)
        return result.scalars().first()

    async def delete_by_transaction_id(self, transaction_id: int) -> None:
        """Soft-delete payment record by transaction ID."""
        payment = await self.find_by_transaction_id(transaction_id)
        if payment:
            await self.delete_by_id(payment.id)

    async def bulk_hard_delete_by_transaction_ids(
        self, transaction_ids: list[int]
    ) -> int:
        """Hard-delete all payment records linked to given transaction IDs."""
        if not transaction_ids:
            return 0
        stmt = delete(RecurrentPayment).where(
            RecurrentPayment.transaction_id.in_(transaction_ids),
            RecurrentPayment.tenant_id == self._tenant_id,
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]

    async def bulk_hard_delete_by_recurrent_ids(self, recurrent_ids: list[int]) -> int:
        """Hard-delete all payment records linked to given recurrent IDs."""
        if not recurrent_ids:
            return 0
        stmt = delete(RecurrentPayment).where(
            RecurrentPayment.recurrent_id.in_(recurrent_ids),
            RecurrentPayment.tenant_id == self._tenant_id,
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]
