"""Account domain API endpoints."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from src.account.dependencies import AccountFilterSet
from src.account.schemas import (
    AccountCloseIn,
    AccountCloseOut,
    AccountClosePreviewOut,
    AccountCreateIn,
    AccountDeleteIn,
    AccountDeleteOut,
    AccountDeletePreviewOut,
    AccountOut,
    AccountUpdateIn,
)
from src.account.service import (
    close_account,
    close_account_preview,
    create_account,
    delete_account,
    delete_account_preview,
    update_account,
)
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
async def create_account_endpoint(
    data: AccountCreateIn, uow: TenantableUnitOfWorkDependency
):
    account = await create_account(data, uow)
    return AccountOut.model_validate(account, from_attributes=True)


@router.get("/{account_id}", response_model=AccountOut)
async def get_account(account_id: int, uow: TenantableUnitOfWorkDependency):
    account = await uow.accounts.get_by_id(account_id)
    return AccountOut.model_validate(account, from_attributes=True)


@router.put("/{account_id}", response_model=AccountOut)
async def update_account_endpoint(
    account_id: int, data: AccountUpdateIn, uow: TenantableUnitOfWorkDependency
):
    account = await update_account(account_id, data, uow)
    return AccountOut.model_validate(account, from_attributes=True)


@router.get("/{account_id}/close-preview", response_model=AccountClosePreviewOut)
async def close_account_preview_endpoint(
    account_id: int,
    uow: TenantableUnitOfWorkDependency,
    closed_at: date = Query(...),
):
    result = await close_account_preview(account_id, closed_at, uow)
    return AccountClosePreviewOut(**result)


@router.post("/{account_id}/close", response_model=AccountCloseOut)
async def close_account_endpoint(
    account_id: int, data: AccountCloseIn, uow: TenantableUnitOfWorkDependency
):
    result = await close_account(
        account_id, data.closed_at, data.mode, data.target_account_id, uow
    )
    return AccountCloseOut(
        account=AccountOut.model_validate(result["account"], from_attributes=True),
        transferred_transactions=result["transferred_transactions"],
        transferred_recurrent=result["transferred_recurrent"],
        deleted_transactions=result["deleted_transactions"],
        deleted_recurrent=result["deleted_recurrent"],
    )


@router.get("/{account_id}/delete-preview", response_model=AccountDeletePreviewOut)
async def delete_account_preview_endpoint(
    account_id: int, uow: TenantableUnitOfWorkDependency
):
    result = await delete_account_preview(account_id, uow)
    return AccountDeletePreviewOut(**result)


@router.post("/{account_id}/delete", response_model=AccountDeleteOut)
async def delete_account_endpoint(
    account_id: int, data: AccountDeleteIn, uow: TenantableUnitOfWorkDependency
):
    result = await delete_account(account_id, data.mode, data.target_account_id, uow)
    return AccountDeleteOut(**result)
