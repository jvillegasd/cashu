"""Recurrent transaction domain API endpoints."""

from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from src.audit.constants import AuditAction, AuditResource
from src.audit.context import AuditContextDependency
from src.audit.service import log_audit_event
from src.dependencies import (
    PaginationDependency,
    TenantableUnitOfWorkDependency,
    get_filters_with_filter_set,
)
from src.pagination import PaginationResponse
from src.recurrent.dependencies import (
    RecurrentTransactionFilterSet,
    require_create_recurrent,
    require_delete_recurrent,
    require_read_recurrent,
    require_update_recurrent,
)
from src.recurrent.schemas import (
    CycleOut,
    RecurrentBurnOut,
    RecurrentTransactionCreateIn,
    RecurrentTransactionOut,
    RecurrentTransactionUpdateIn,
)
from src.recurrent.service import (
    enrich_cycles_with_payments,
    generate_cycles_for_month,
)
from src.schemas import QueryFilter

RecurrentFiltersDep = Annotated[
    list[QueryFilter],
    Depends(get_filters_with_filter_set(RecurrentTransactionFilterSet)),
]

router = APIRouter(prefix="/recurrent-transactions", tags=["Recurrent Transactions"])


@router.get(
    "",
    response_model=PaginationResponse[RecurrentTransactionOut],
    dependencies=[require_read_recurrent],
)
async def list_recurrent_transactions(
    request: Request,
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
    filters: RecurrentFiltersDep,
):
    result = await uow.recurrent_transactions.find_all(
        filters=filters,
        pagination=pagination,
        sort_by=pagination.sort_by or "anchor_date",
        sort_order=pagination.sort_order,
    )

    cycle_date_str = request.query_params.get("cycle_date")
    ref = date.fromisoformat(cycle_date_str) if cycle_date_str else date.today()

    # Generate cycles for each item (skip expired)
    cycles_map: dict[int, list[CycleOut]] = {}
    for item in result.items:
        if item.end_date and item.end_date < ref.replace(day=1):
            cycles_map[item.id] = []
            continue
        cycles_map[item.id] = generate_cycles_for_month(
            item.anchor_date, item.cadence, ref
        )

    # Batch-enrich with payment status
    await enrich_cycles_with_payments(result.items, cycles_map, uow)

    items = []
    for i in result.items:
        out = RecurrentTransactionOut.model_validate(i, from_attributes=True)
        out.cycles = cycles_map.get(i.id, [])
        items.append(out)

    return PaginationResponse.from_pagination_result(result, items)


@router.get(
    "/burn",
    response_model=RecurrentBurnOut,
    dependencies=[require_read_recurrent],
)
async def get_monthly_burn(uow: TenantableUnitOfWorkDependency):
    today = date.today()
    prev_month = (today.replace(day=1) - timedelta(days=1)).replace(day=1)

    result = await uow.recurrent_transactions.get_monthly_burn()
    current_paid = await uow.recurrent_transactions.get_recurring_expenses_for_month(
        today
    )
    previous_paid = await uow.recurrent_transactions.get_recurring_expenses_for_month(
        prev_month
    )
    return RecurrentBurnOut(
        total_income=float(result["total_income"]),
        total_expenses=float(result["total_expenses"]),
        current_month_paid=float(current_paid),
        previous_month_paid=float(previous_paid),
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=RecurrentTransactionOut,
    dependencies=[require_create_recurrent],
)
async def create_recurrent_transaction(
    data: RecurrentTransactionCreateIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    recurrent = await uow.recurrent_transactions.create(**data.model_dump())
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.RECURRENT_CREATED,
            resource_type=AuditResource.RECURRENT_TRANSACTION,
            resource_id=recurrent.id,
            details={
                "merchant": recurrent.merchant,
                "cadence": recurrent.cadence,
            },
        ),
    )
    return RecurrentTransactionOut.model_validate(recurrent, from_attributes=True)


@router.get(
    "/{recurrent_id}",
    response_model=RecurrentTransactionOut,
    dependencies=[require_read_recurrent],
)
async def get_recurrent_transaction(
    recurrent_id: int, uow: TenantableUnitOfWorkDependency
):
    recurrent = await uow.recurrent_transactions.get_by_id(recurrent_id)
    return RecurrentTransactionOut.model_validate(recurrent, from_attributes=True)


@router.put(
    "/{recurrent_id}",
    response_model=RecurrentTransactionOut,
    dependencies=[require_update_recurrent],
)
async def update_recurrent_transaction(
    recurrent_id: int,
    data: RecurrentTransactionUpdateIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    recurrent = await uow.recurrent_transactions.update_by_id(
        recurrent_id, **data.model_dump(exclude_unset=True)
    )
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.RECURRENT_UPDATED,
            resource_type=AuditResource.RECURRENT_TRANSACTION,
            resource_id=recurrent.id,
            details={
                "merchant": recurrent.merchant,
                "cadence": recurrent.cadence,
            },
        ),
    )
    return RecurrentTransactionOut.model_validate(recurrent, from_attributes=True)


@router.delete(
    "/{recurrent_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[require_delete_recurrent],
)
async def delete_recurrent_transaction(
    recurrent_id: int,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    recurrent = await uow.recurrent_transactions.get_by_id(recurrent_id)
    await uow.recurrent_transactions.delete_by_id(recurrent_id)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.RECURRENT_DELETED,
            resource_type=AuditResource.RECURRENT_TRANSACTION,
            resource_id=recurrent_id,
            details={
                "merchant": recurrent.merchant if recurrent else None,
                "cadence": recurrent.cadence if recurrent else None,
            },
        ),
    )
