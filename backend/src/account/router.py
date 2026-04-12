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
from src.audit.constants import AuditAction, AuditResource
from src.audit.context import AuditContextDependency
from src.audit.service import log_audit_event
from src.auth.dependencies import verified_user
from src.auth.schemas import UserOut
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
    user: UserOut = Depends(verified_user),
):
    result = await uow.accounts.find_all(
        filters=filters,
        pagination=pagination,
        sort_by=pagination.sort_by,
        sort_order=pagination.sort_order,
    )

    settings = await uow.user_settings.get_or_create_by_user_id(user.id)
    primary_currency = settings.primary_currency

    # Fetch the latest rate map once and compute conversions in memory.
    # The prior per-account helper issued 3+ queries per foreign account
    # (latest_date, rates_for_date, get_rate_for_currency_date), so the
    # dashboard's page=-1 listing could explode into dozens of roundtrips.
    needs_conversion = any(a.currency != primary_currency for a in result.items)
    latest_rates: dict[str, float] = {}
    primary_rate: float | None = None
    if needs_conversion:
        latest_date = await uow.exchange_rates.get_latest_date()
        if latest_date is not None:
            rate_map = await uow.exchange_rates.get_rates_for_date(latest_date)
            latest_rates = {c: float(r) for c, r in rate_map.items()}
            primary_rate = latest_rates.get(primary_currency)

    account_outs = []
    for account in result.items:
        out = AccountOut.model_validate(account, from_attributes=True)
        if account.currency != primary_currency and primary_rate is not None:
            source_rate = latest_rates.get(account.currency)
            if source_rate:
                out.converted_balance = round(
                    float(account.balance) * (primary_rate / source_rate), 4
                )
        account_outs.append(out)

    return PaginationResponse.from_pagination_result(result, account_outs)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=AccountOut,
    dependencies=[require_create_account],
)
async def create_account_endpoint(
    data: AccountCreateIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    account = await create_account(data, uow)
    await _notify_account(
        uow, account.id, account.name, NotificationType.ACCOUNT_CREATED
    )
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.ACCOUNT_CREATED,
            resource_type=AuditResource.ACCOUNT,
            resource_id=account.id,
            details={
                "name": account.name,
                "type": account.type,
                "currency": account.currency,
            },
        ),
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
    account_id: int,
    data: AccountUpdateIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    account = await update_account(account_id, data, uow)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.ACCOUNT_UPDATED,
            resource_type=AuditResource.ACCOUNT,
            resource_id=account.id,
            details={"name": account.name},
        ),
    )
    return AccountOut.model_validate(account, from_attributes=True)


@router.post(
    "/{account_id}/close",
    response_model=AccountCloseOut,
    dependencies=[require_delete_account],
)
async def close_account_endpoint(
    account_id: int,
    data: AccountCloseIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    account = await close_account(account_id, data.closed_at, uow)
    await _notify_account(
        uow, account.id, account.name, NotificationType.ACCOUNT_CLOSED
    )
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.ACCOUNT_CLOSED,
            resource_type=AuditResource.ACCOUNT,
            resource_id=account.id,
            details={"name": account.name, "closed_at": data.closed_at.isoformat()},
        ),
    )
    return AccountCloseOut(
        account=AccountOut.model_validate(account, from_attributes=True),
    )


@router.post(
    "/{account_id}/reopen",
    response_model=AccountOut,
    dependencies=[require_update_account],
)
async def reopen_account_endpoint(
    account_id: int,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    account = await reopen_account(account_id, uow)
    await _notify_account(
        uow, account.id, account.name, NotificationType.ACCOUNT_REOPENED
    )
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.ACCOUNT_REOPENED,
            resource_type=AuditResource.ACCOUNT,
            resource_id=account.id,
            details={"name": account.name},
        ),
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
    account_id: int,
    data: AccountDeleteIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    result = await delete_account(account_id, data.mode, data.target_account_id, uow)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.ACCOUNT_DELETED,
            resource_type=AuditResource.ACCOUNT,
            resource_id=account_id,
            details={
                "mode": data.mode,
                "target_account_id": data.target_account_id,
                "transactions_moved": result.get("transactions_moved"),
            },
        ),
    )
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
