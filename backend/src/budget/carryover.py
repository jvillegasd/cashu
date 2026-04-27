"""Budget carryover propagation."""

from decimal import Decimal

from src.budget.constants import BudgetRolloverType
from src.interfaces import IUnitOfWork

ZERO = Decimal("0")


async def propagate_carryover_forward(
    uow: IUnitOfWork,
    budget_category_id: int,
    from_period_id: int,
) -> None:
    """Propagate a changed allocation's available amount into later periods.

    Periods strictly before ``rollover_start_period_id`` get a forced
    ``carryover_in`` of zero; from the start period onward, each period's
    ``carryover_in`` mirrors the previous period's ``available``.
    """
    budget_category = await uow.budget_categories.get_by_id(budget_category_id)
    if budget_category.rollover_type != BudgetRolloverType.ENABLED:
        return

    current = await uow.budget_category_allocations.find_for_period_and_category(
        from_period_id, budget_category_id
    )
    if current is None:
        return

    current_period = await uow.budget_periods.get_by_id(from_period_id)
    later_allocations = await uow.budget_category_allocations.next_for_category(
        budget_category_id, current_period.period_start
    )
    carryover: Decimal = current.available
    for allocation in later_allocations:
        if (
            budget_category.rollover_start_period_id is not None
            and allocation.budget_period_id <= budget_category.rollover_start_period_id
        ):
            new_carryover = ZERO
        else:
            new_carryover = carryover
        if allocation.carryover_in == new_carryover:
            break
        allocation.carryover_in = new_carryover
        await uow.session.flush()
        await uow.session.refresh(allocation)
        carryover = allocation.available
