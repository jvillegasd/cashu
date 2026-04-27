"""Transaction-side hooks for stored budget activity."""

from decimal import Decimal

from src.budget.carryover import propagate_carryover_forward
from src.budget.materialization import ensure_budget_categories, get_or_create_period
from src.budget.service import get_budget_settings
from src.interfaces import IUnitOfWork
from src.transaction.models import Transaction

ZERO = Decimal("0")


async def _converted_amount(
    uow: IUnitOfWork, txn: Transaction, primary_currency: str
) -> Decimal:
    amount = Decimal(str(txn.amount))
    if txn.currency == primary_currency:
        return amount
    if txn.exchange_rate_value is None:
        return ZERO
    primary_rate = await uow.exchange_rates.get_rate_for_currency_date(
        primary_currency, txn.date
    )
    if primary_rate is None:
        return ZERO
    return amount * (
        Decimal(str(primary_rate.rate)) / Decimal(str(txn.exchange_rate_value))
    )


async def _apply_delta(uow: IUnitOfWork, txn: Transaction, multiplier: int) -> None:
    if not isinstance(txn.category_id, int):
        return

    budget = await get_budget_settings(uow)
    if not isinstance(budget.id, int) or not isinstance(budget.primary_currency, str):
        return
    await ensure_budget_categories(uow, budget)
    budget_category = await uow.budget_categories.find_by_budget_and_category(
        budget.id, txn.category_id
    )
    if budget_category is None or not budget_category.is_active:
        return

    period = await get_or_create_period(uow, budget, txn.date)
    allocation = await uow.budget_category_allocations.find_for_period_and_category(
        period.id, budget_category.id
    )
    if allocation is None:
        return

    amount = await _converted_amount(uow, txn, budget.primary_currency)
    allocation = await uow.budget_category_allocations.increment_activity(
        allocation.id,
        amount * multiplier,
        is_recurring=txn.recurrent_id is not None,
    )
    await propagate_carryover_forward(
        uow, allocation.budget_category_id, allocation.budget_period_id
    )


async def apply_transaction(uow: IUnitOfWork, txn: Transaction) -> None:
    await _apply_delta(uow, txn, 1)


async def revert_transaction(uow: IUnitOfWork, txn: Transaction) -> None:
    await _apply_delta(uow, txn, -1)


async def reapply_transaction(
    uow: IUnitOfWork, old: Transaction, new: Transaction
) -> None:
    await revert_transaction(uow, old)
    await apply_transaction(uow, new)
