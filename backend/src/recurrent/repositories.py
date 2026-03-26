"""Recurrent transaction domain repository."""

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from src.category.models import Category, CategoryGroup
from src.recurrent.models import RecurrentPayment, RecurrentTransaction
from src.tenant.repositories import TenantableRepository
from src.transaction.models import Transaction


def _not_hidden() -> list:
    """Conditions to exclude hidden categories and category groups."""
    return [
        or_(Category.hidden.is_(False), Category.hidden.is_(None)),
        or_(CategoryGroup.hidden.is_(False), CategoryGroup.hidden.is_(None)),
    ]


def _not_expired(today: date) -> list:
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
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(RecurrentTransaction, session, tenant_id)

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
        return result.scalar_one()


class RecurrentPaymentRepository(TenantableRepository[RecurrentPayment]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(RecurrentPayment, session, tenant_id)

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
