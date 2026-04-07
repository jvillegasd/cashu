"""Account domain API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from src.account.dependencies import (
    AccountFilterSet,
    require_create_account,
    require_delete_account,
    require_read_account,
    require_update_account,
)
from src.account.schemas import (
    AccountCloseIn,
    AccountCloseOut,
    AccountCreateIn,
    AccountDeleteIn,
    AccountDeleteOut,
    AccountDeletePreviewOut,
    AccountOut,
    AccountUpdateIn,
)
from src.account.service import (
    close_account,
    create_account,
    delete_account,
    delete_account_preview,
    reopen_account,
    update_account,
)
from src.dependencies import (
    PaginationDependency,
    TenantableUnitOfWorkDependency,
    get_filters_with_filter_set,
)
from src.notification.constants import NotificationType
from src.pagination import PaginationResponse
from src.schemas import QueryFilter

AccountFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(AccountFilterSet))
]

router = APIRouter(prefix="/accounts", tags=["Accounts"])


@router.get(
    "",
    response_model=PaginationResponse[AccountOut],
    dependencies=[require_read_account],
)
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


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=AccountOut,
    dependencies=[require_create_account],
)
async def create_account_endpoint(
    data: AccountCreateIn, uow: TenantableUnitOfWorkDependency
):
    account = await create_account(data, uow)
    await _notify_account(
        uow, account.id, account.name, NotificationType.ACCOUNT_CREATED
    )
    return AccountOut.model_validate(account, from_attributes=True)


@router.get(
    "/{account_id}",
    response_model=AccountOut,
    dependencies=[require_read_account],
)
async def get_account(account_id: int, uow: TenantableUnitOfWorkDependency):
    account = await uow.accounts.get_by_id(account_id)
    return AccountOut.model_validate(account, from_attributes=True)


@router.put(
    "/{account_id}",
    response_model=AccountOut,
    dependencies=[require_update_account],
)
async def update_account_endpoint(
    account_id: int, data: AccountUpdateIn, uow: TenantableUnitOfWorkDependency
):
    account = await update_account(account_id, data, uow)
    return AccountOut.model_validate(account, from_attributes=True)


@router.post(
    "/{account_id}/close",
    response_model=AccountCloseOut,
    dependencies=[require_delete_account],
)
async def close_account_endpoint(
    account_id: int, data: AccountCloseIn, uow: TenantableUnitOfWorkDependency
):
    account = await close_account(account_id, data.closed_at, uow)
    await _notify_account(
        uow, account.id, account.name, NotificationType.ACCOUNT_CLOSED
    )
    return AccountCloseOut(
        account=AccountOut.model_validate(account, from_attributes=True),
    )


@router.post(
    "/{account_id}/reopen",
    response_model=AccountOut,
    dependencies=[require_update_account],
)
async def reopen_account_endpoint(account_id: int, uow: TenantableUnitOfWorkDependency):
    account = await reopen_account(account_id, uow)
    await _notify_account(
        uow, account.id, account.name, NotificationType.ACCOUNT_REOPENED
    )
    return AccountOut.model_validate(account, from_attributes=True)


@router.get(
    "/{account_id}/delete-preview",
    response_model=AccountDeletePreviewOut,
    dependencies=[require_delete_account],
)
async def delete_account_preview_endpoint(
    account_id: int, uow: TenantableUnitOfWorkDependency
):
    result = await delete_account_preview(account_id, uow)
    return AccountDeletePreviewOut(**result)


@router.post(
    "/{account_id}/delete",
    response_model=AccountDeleteOut,
    dependencies=[require_delete_account],
)
async def delete_account_endpoint(
    account_id: int, data: AccountDeleteIn, uow: TenantableUnitOfWorkDependency
):
    result = await delete_account(account_id, data.mode, data.target_account_id, uow)
    return AccountDeleteOut(**result)


async def _notify_account(
    uow: TenantableUnitOfWorkDependency,
    account_id: int,
    account_name: str,
    notification_type: "NotificationType",
) -> None:
    from src.notification.constants import NotificationCategory, ReferenceType
    from src.notification.service import create_notification

    uid: int = uow._user_id  # type: ignore[assignment]

    titles = {
        NotificationType.ACCOUNT_CREATED: f"Account '{account_name}' created",
        NotificationType.ACCOUNT_CLOSED: f"Account '{account_name}' closed",
        NotificationType.ACCOUNT_REOPENED: f"Account '{account_name}' reopened",
    }

    await create_notification(
        uow,
        user_id=uid,
        category=NotificationCategory.ACCOUNT_EVENT,
        type=notification_type,
        title=titles[notification_type],
        reference_type=ReferenceType.ACCOUNT,
        reference_id=account_id,
    )
