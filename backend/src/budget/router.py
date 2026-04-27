"""Budget domain API endpoints."""

from datetime import date
from typing import Annotated, Dict, List

from fastapi import APIRouter, Depends, Query, status
from src.audit.constants import AuditAction, AuditResource
from src.audit.context import AuditContextDependency
from src.audit.service import log_audit_event
from src.auth.dependencies import verified_user
from src.auth.schemas import UserOut
from src.budget import service
from src.budget.dependencies import (
    BudgetFilterSet,
    parsed_budget_clear_month,
    parsed_budget_copy,
    parsed_budget_create,
    parsed_budget_move,
    require_create_budget,
    require_delete_budget,
    require_read_budget,
    require_update_budget,
)
from src.budget.materialization import get_or_create_period
from src.budget.periods import list_periods_for_year
from src.budget.schemas import (
    BudgetCategoryCreateIn,
    BudgetCategoryOut,
    BudgetCategoryUpdateIn,
    BudgetCopyIn,
    BudgetCreateIn,
    BudgetMoveIn,
    BudgetMoveOut,
    BudgetOut,
    BudgetSettingsOut,
    BudgetSettingsUpdateIn,
    BudgetSuggestionsOut,
    BudgetSummaryOut,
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
settings_router = APIRouter(prefix="/budget", tags=["Budget"])


@router.get(
    "", response_model=PaginationResponse[BudgetOut], dependencies=[require_read_budget]
)
async def list_budgets(
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
    filters: BudgetFiltersDep,
    user: UserOut = Depends(verified_user),
):
    budget, period = await service.ensure_period_for_month(date.today(), uow, user.id)
    items = await service.list_budget_allocations(period.period_start, uow, user.id)
    return PaginationResponse(
        items=items,
        total=len(items),
        page=pagination.page,
        page_size=pagination.page_size,
    )


@router.get(
    "/summary", response_model=BudgetSummaryOut, dependencies=[require_read_budget]
)
async def budget_summary(
    uow: TenantableUnitOfWorkDependency,
    month: date = Query(..., description="Month to summarize (yyyy-MM-dd)"),
    user: UserOut = Depends(verified_user),
):
    budget = await service.get_budget_settings(uow, user.id)
    return await service.get_budget_summary(
        month,
        uow,
        primary_currency=budget.primary_currency,
        period_type=budget.period_type,
        anchor=budget.period_anchor,
        interval=budget.period_interval,
    )


@router.get(
    "/activity", response_model=Dict[int, float], dependencies=[require_read_budget]
)
async def get_month_activity(
    uow: TenantableUnitOfWorkDependency,
    month: date = Query(..., description="Month to compute activity for"),
    user: UserOut = Depends(verified_user),
):
    _, period = await service.ensure_period_for_month(month, uow, user.id)
    allocations = await uow.budget_category_allocations.list_for_period(period.id)
    return {
        allocation.budget_category.category_id: float(allocation.activity)
        for allocation in allocations
    }


@router.get("/periods", dependencies=[require_read_budget])
async def list_budget_periods(
    uow: TenantableUnitOfWorkDependency,
    year: int = Query(..., description="Year to list periods for"),
    user: UserOut = Depends(verified_user),
):
    budget = await service.get_budget_settings(uow, user.id)
    periods = list_periods_for_year(
        year, budget.period_type, budget.period_anchor, budget.period_interval
    )
    materialized = []
    for period_start, period_end in periods:
        period = await uow.budget_periods.find_by_start(budget.id, period_start)
        if period is None:
            period = await get_or_create_period(uow, budget, period_start)
        materialized.append(
            {
                "period_start": period.period_start.isoformat(),
                "period_end": period.period_end.isoformat(),
            }
        )
    return materialized


@router.get(
    "/suggestions",
    response_model=BudgetSuggestionsOut,
    dependencies=[require_read_budget],
)
async def budget_suggestions(
    uow: TenantableUnitOfWorkDependency,
    month: date = Query(..., description="Month (yyyy-MM-dd)"),
    category_id: int = Query(..., description="Category ID"),
    user: UserOut = Depends(verified_user),
):
    budget = await service.get_budget_settings(uow, user.id)
    return await service.get_budget_suggestions(
        month,
        category_id,
        uow,
        primary_currency=budget.primary_currency,
        period_type=budget.period_type,
        anchor=budget.period_anchor,
        interval=budget.period_interval,
        base_income=budget.base_income_mode,
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=BudgetOut,
    dependencies=[require_create_budget],
)
async def create_budget(
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
    data: BudgetCreateIn = Depends(parsed_budget_create),
    user: UserOut = Depends(verified_user),
):
    allocation, created = await service.upsert_budget(
        data.month, data.category_id, data.budgeted, uow, user.id
    )
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.BUDGET_CREATED
            if created
            else AuditAction.BUDGET_UPDATED,
            resource_type=AuditResource.BUDGET,
            resource_id=allocation.id,
            details={
                "month": allocation.budget_period.period_start.isoformat(),
                "category_id": allocation.budget_category.category_id,
                "budgeted": str(allocation.budgeted),
            },
        ),
    )
    return service._to_budget_out(allocation)


@router.put(
    "/{budget_id}",
    response_model=BudgetOut,
    dependencies=[require_update_budget],
)
async def update_budget(
    budget_id: int,
    data: BudgetUpdateIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
    user: UserOut = Depends(verified_user),
):
    allocation = await service.update_budget_by_id(budget_id, data.budgeted, uow)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.BUDGET_UPDATED,
            resource_type=AuditResource.BUDGET,
            resource_id=allocation.id,
            details={"budgeted": str(allocation.budgeted)},
        ),
    )
    return service._to_budget_out(allocation)


@router.post(
    "/move", response_model=BudgetMoveOut, dependencies=[require_update_budget]
)
async def move_budget_endpoint(
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
    data: BudgetMoveIn = Depends(parsed_budget_move),
    user: UserOut = Depends(verified_user),
):
    from_new, to_new = await service.move_budget(
        data.month,
        data.from_category_id,
        data.to_category_id,
        data.amount,
        uow,
        user.id,
    )
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.BUDGET_UPDATED,
            resource_type=AuditResource.BUDGET,
            resource_id=None,
            details=data.model_dump(mode="json"),
        ),
    )
    return BudgetMoveOut(
        from_category_id=data.from_category_id,
        from_new_budgeted=float(from_new),
        to_category_id=data.to_category_id,
        to_new_budgeted=float(to_new),
        amount_moved=float(data.amount),
    )


@router.post(
    "/copy", response_model=List[BudgetOut], dependencies=[require_create_budget]
)
async def copy_budget(
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
    data: BudgetCopyIn = Depends(parsed_budget_copy),
    user: UserOut = Depends(verified_user),
):
    result = await service.copy_budget(data, uow, user.id)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.BUDGET_COPIED,
            resource_type=AuditResource.BUDGET,
            resource_id=None,
            details={
                "source_month": data.source_month.isoformat(),
                "target_month": data.target_month.isoformat(),
                "count": len(result),
            },
        ),
    )
    return result


@router.delete(
    "/clear",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[require_delete_budget],
)
async def clear_budgets(
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
    month: date = Depends(parsed_budget_clear_month),
    user: UserOut = Depends(verified_user),
):
    count = await service.clear_budgets_for_period(month, uow, user.id)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.BUDGET_CLEARED,
            resource_type=AuditResource.BUDGET,
            resource_id=None,
            details={"month": month.isoformat(), "count": count},
        ),
    )


@router.delete(
    "/{budget_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[require_delete_budget],
)
async def delete_budget(
    budget_id: int,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
    user: UserOut = Depends(verified_user),
):
    allocation = await service.delete_budget_by_id(budget_id, uow)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.BUDGET_DELETED,
            resource_type=AuditResource.BUDGET,
            resource_id=budget_id,
            details={
                "month": allocation.budget_period.period_start.isoformat(),
                "category_id": allocation.budget_category.category_id,
            },
        ),
    )


@settings_router.get(
    "", response_model=BudgetSettingsOut, dependencies=[require_read_budget]
)
async def get_budget_settings_endpoint(
    uow: TenantableUnitOfWorkDependency,
    user: UserOut = Depends(verified_user),
):
    budget = await service.get_budget_settings(uow, user.id)
    return BudgetSettingsOut.model_validate(budget, from_attributes=True)


@settings_router.put(
    "", response_model=BudgetSettingsOut, dependencies=[require_update_budget]
)
async def update_budget_settings_endpoint(
    data: BudgetSettingsUpdateIn,
    uow: TenantableUnitOfWorkDependency,
    user: UserOut = Depends(verified_user),
):
    budget = await service.update_budget_settings(data, uow, user.id)
    return BudgetSettingsOut.model_validate(budget, from_attributes=True)


@settings_router.post(
    "/reconcile", response_model=BudgetSummaryOut, dependencies=[require_update_budget]
)
async def reconcile_budget_period(
    uow: TenantableUnitOfWorkDependency,
    period_start: date = Query(...),
):
    return await service.reconcile_period(period_start, uow)


@settings_router.get(
    "/categories",
    response_model=list[BudgetCategoryOut],
    dependencies=[require_read_budget],
)
async def list_budget_categories(
    uow: TenantableUnitOfWorkDependency,
    user: UserOut = Depends(verified_user),
):
    categories = await service.list_budget_categories(uow, user.id)
    return [
        BudgetCategoryOut.model_validate(category, from_attributes=True)
        for category in categories
    ]


@settings_router.post(
    "/categories",
    response_model=BudgetCategoryOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[require_create_budget],
)
async def create_budget_category(
    data: BudgetCategoryCreateIn,
    uow: TenantableUnitOfWorkDependency,
    user: UserOut = Depends(verified_user),
):
    category = await service.create_budget_category(data, uow, user.id)
    return BudgetCategoryOut.model_validate(category, from_attributes=True)


@settings_router.put(
    "/categories/{budget_category_id}",
    response_model=BudgetCategoryOut,
    dependencies=[require_update_budget],
)
async def update_budget_category(
    budget_category_id: int,
    data: BudgetCategoryUpdateIn,
    uow: TenantableUnitOfWorkDependency,
    user: UserOut = Depends(verified_user),
):
    category = await service.update_budget_category(
        budget_category_id, data, uow, user.id
    )
    return BudgetCategoryOut.model_validate(category, from_attributes=True)


@settings_router.delete(
    "/categories/{budget_category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[require_delete_budget],
)
async def delete_budget_category(
    budget_category_id: int,
    uow: TenantableUnitOfWorkDependency,
):
    await service.delete_budget_category(budget_category_id, uow)
