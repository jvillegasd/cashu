"""Budget allocation domain API endpoints."""

from calendar import monthrange
from datetime import date
from typing import List

from fastapi import APIRouter, status
from sqlalchemy import func, select
from src.budget_allocation.schemas import (
    BudgetCopyIn,
    BudgetCreateIn,
    BudgetOut,
    BudgetUpdateIn,
)
from fastapi import Depends
from src.dependencies import (
    PaginationDependency,
    TenantableUnitOfWorkDependency,
    get_filters_with_filter_set,
)
from src.pagination import PaginationResponse
from src.schemas import QueryFilter
from src.transaction.models import Transaction

from .dependencies import BudgetFilterSet

from typing import Annotated

BudgetFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(BudgetFilterSet))
]

router = APIRouter(prefix="/budgets", tags=["Budgets"])


async def _compute_activity(
    uow: TenantableUnitOfWorkDependency,
    month: date,
    category_ids: list[int],
) -> dict[int, float]:
    """Sum transaction amounts per category for a given month."""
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
            Transaction.tenant_id == uow._tenant_id,
            Transaction.deleted_at.is_(None),
        )
        .group_by(Transaction.category_id)
    )

    result = await uow.session.execute(stmt)
    return {row.category_id: float(row.total) for row in result.all()}


@router.get("", response_model=PaginationResponse[BudgetOut])
async def list_budgets(
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
    filters: BudgetFiltersDep,
):
    result = await uow.budgets.find_all(
        filters=filters,
        pagination=pagination,
        sort_by=pagination.sort_by or "month",
        sort_order=pagination.sort_order,
    )

    # Compute activity from transactions
    if result.items:
        month = result.items[0].month
        category_ids = [b.category_id for b in result.items]
        activity_map = await _compute_activity(uow, month, category_ids)
    else:
        activity_map = {}

    budget_outs = []
    for b in result.items:
        out = BudgetOut.model_validate(b, from_attributes=True)
        out.activity = activity_map.get(b.category_id, 0)
        budget_outs.append(out)

    return PaginationResponse.from_pagination_result(result, budget_outs)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=BudgetOut)
async def create_budget(data: BudgetCreateIn, uow: TenantableUnitOfWorkDependency):
    # Upsert: update if exists, create if not
    existing = await uow.budgets.find_by_month_and_category(data.month, data.category_id)
    if existing:
        budget = await uow.budgets.update_by_id(existing.id, budgeted=data.budgeted)
    else:
        budget = await uow.budgets.create(**data.model_dump())

    activity_map = await _compute_activity(uow, budget.month, [budget.category_id])
    out = BudgetOut.model_validate(budget, from_attributes=True)
    out.activity = activity_map.get(budget.category_id, 0)
    return out


@router.put("/{budget_id}", response_model=BudgetOut)
async def update_budget(
    budget_id: int, data: BudgetUpdateIn, uow: TenantableUnitOfWorkDependency
):
    budget = await uow.budgets.update_by_id(
        budget_id, **data.model_dump(exclude_unset=True)
    )

    activity_map = await _compute_activity(uow, budget.month, [budget.category_id])
    out = BudgetOut.model_validate(budget, from_attributes=True)
    out.activity = activity_map.get(budget.category_id, 0)
    return out


@router.post("/copy", response_model=List[BudgetOut])
async def copy_budget(data: BudgetCopyIn, uow: TenantableUnitOfWorkDependency):
    from src.budget_allocation import service

    return await service.copy_budget(data, uow)


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_budget(budget_id: int, uow: TenantableUnitOfWorkDependency):
    await uow.budgets.delete_by_id(budget_id)
