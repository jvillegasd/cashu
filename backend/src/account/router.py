"""Account domain API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from src.account.dependencies import AccountFilterSet
from src.account.schemas import AccountCreateIn, AccountOut, AccountUpdateIn
from src.dependencies import (
    PaginationDependency,
    TenantableUnitOfWorkDependency,
    get_filters_with_filter_set,
)
from src.pagination import PaginationResponse
from src.schemas import QueryFilter

AccountFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(AccountFilterSet))
]

router = APIRouter(prefix="/accounts", tags=["Accounts"])


@router.get("", response_model=PaginationResponse[AccountOut])
async def list_accounts(
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
    filters: AccountFiltersDep,
):
    result = await uow.accounts.find_all(
        filters=filters,
        pagination=pagination,
        sort_by=pagination.sort_by,
        sort_order=pagination.sort_order,
    )
    return PaginationResponse.from_pagination_result(
        result,
        [AccountOut.model_validate(i, from_attributes=True) for i in result.items],
    )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=AccountOut)
async def create_account(data: AccountCreateIn, uow: TenantableUnitOfWorkDependency):
    account = await uow.accounts.create(**data.model_dump())
    return AccountOut.model_validate(account, from_attributes=True)


@router.get("/{account_id}", response_model=AccountOut)
async def get_account(account_id: int, uow: TenantableUnitOfWorkDependency):
    account = await uow.accounts.get_by_id(account_id)
    return AccountOut.model_validate(account, from_attributes=True)


@router.put("/{account_id}", response_model=AccountOut)
async def update_account(
    account_id: int, data: AccountUpdateIn, uow: TenantableUnitOfWorkDependency
):
    account = await uow.accounts.update_by_id(
        account_id, **data.model_dump(exclude_unset=True)
    )
    return AccountOut.model_validate(account, from_attributes=True)


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(account_id: int, uow: TenantableUnitOfWorkDependency):
    await uow.accounts.delete_by_id(account_id)
