"""Budget allocation domain API endpoints."""

from typing import Annotated, List

from fastapi import APIRouter, Depends, status
from src.budget_allocation.dependencies import BudgetFilterSet
from src.budget_allocation.schemas import (
    BudgetCopyIn,
    BudgetCreateIn,
    BudgetOut,
    BudgetUpdateIn,
)
from src.dependencies import (
    PaginationDependency,
    TenantableUnitOfWorkDependency,
    get_filters_with_filter_set,
)
from src.pagination import PaginationResponse
from src.schemas import QueryFilter

BudgetFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(BudgetFilterSet))
]

router = APIRouter(prefix="/budgets", tags=["Budgets"])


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
    return PaginationResponse.from_pagination_result(
        result,
        [BudgetOut.model_validate(i, from_attributes=True) for i in result.items],
    )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=BudgetOut)
async def create_budget(data: BudgetCreateIn, uow: TenantableUnitOfWorkDependency):
    budget = await uow.budgets.create(**data.model_dump())
    return BudgetOut.model_validate(budget, from_attributes=True)


@router.put("/{budget_id}", response_model=BudgetOut)
async def update_budget(
    budget_id: int, data: BudgetUpdateIn, uow: TenantableUnitOfWorkDependency
):
    budget = await uow.budgets.update_by_id(
        budget_id, **data.model_dump(exclude_unset=True)
    )
    return BudgetOut.model_validate(budget, from_attributes=True)


@router.post("/copy", response_model=List[BudgetOut])
async def copy_budget(data: BudgetCopyIn, uow: TenantableUnitOfWorkDependency):
    from src.budget_allocation import service

    return await service.copy_budget(data, uow)


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_budget(budget_id: int, uow: TenantableUnitOfWorkDependency):
    await uow.budgets.delete_by_id(budget_id)
