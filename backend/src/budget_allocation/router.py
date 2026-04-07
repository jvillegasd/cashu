"""Budget allocation domain API endpoints."""

from datetime import date
from typing import Annotated, Dict, List

from fastapi import APIRouter, Depends, Query, status
from src.audit.constants import AuditAction, AuditResource
from src.audit.context import AuditContextDependency
from src.audit.service import log_audit_event
from src.budget_allocation.schemas import (
    BudgetCopyIn,
    BudgetCreateIn,
    BudgetOut,
    BudgetSummaryOut,
    BudgetUpdateIn,
)
from src.budget_allocation.service import compute_activity, get_budget_summary
from src.dependencies import (
    PaginationDependency,
    TenantableUnitOfWorkDependency,
    get_filters_with_filter_set,
)
from src.pagination import PaginationResponse
from src.schemas import QueryFilter

from .dependencies import (
    BudgetFilterSet,
    require_create_budget,
    require_delete_budget,
    require_read_budget,
    require_update_budget,
)

BudgetFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(BudgetFilterSet))
]

router = APIRouter(prefix="/budgets", tags=["Budgets"])


@router.get(
    "",
    response_model=PaginationResponse[BudgetOut],
    dependencies=[require_read_budget],
)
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
        activity_map = await compute_activity(uow, month, category_ids)
    else:
        activity_map = {}

    budget_outs = []
    for b in result.items:
        out = BudgetOut.model_validate(b, from_attributes=True)
        out.activity = activity_map.get(b.category_id, 0)
        budget_outs.append(out)

    return PaginationResponse.from_pagination_result(result, budget_outs)


@router.get(
    "/summary",
    response_model=BudgetSummaryOut,
    dependencies=[require_read_budget],
)
async def budget_summary(
    uow: TenantableUnitOfWorkDependency,
    month: date = Query(..., description="Month to summarize (yyyy-MM-dd)"),
):
    """Complete budget summary with totals, activity split, and per-category data."""
    return await get_budget_summary(month, uow)


@router.get(
    "/activity",
    response_model=Dict[int, float],
    dependencies=[require_read_budget],
)
async def get_month_activity(
    uow: TenantableUnitOfWorkDependency,
    month: date = Query(..., description="Month to compute activity for (yyyy-MM-dd)"),
):
    """Return transaction sums per category for all categories in a month."""
    cats = await uow.categories.find_all()
    category_ids = [c.id for c in cats.items]
    return await compute_activity(uow, month, category_ids)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=BudgetOut,
    dependencies=[require_create_budget],
)
async def create_budget(
    data: BudgetCreateIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    # Upsert: update if exists, create if not
    existing = await uow.budgets.find_by_month_and_category(
        data.month, data.category_id
    )
    if existing:
        budget = await uow.budgets.update_by_id(existing.id, budgeted=data.budgeted)
        audit_action = AuditAction.BUDGET_UPDATED
    else:
        budget = await uow.budgets.create(**data.model_dump())
        audit_action = AuditAction.BUDGET_CREATED

    await log_audit_event(
        uow,
        audit.event(
            action=audit_action,
            resource_type=AuditResource.BUDGET,
            resource_id=budget.id,
            details={
                "month": budget.month.isoformat(),
                "category_id": budget.category_id,
                "budgeted": str(budget.budgeted),
            },
        ),
    )

    activity_map = await compute_activity(uow, budget.month, [budget.category_id])
    out = BudgetOut.model_validate(budget, from_attributes=True)
    out.activity = activity_map.get(budget.category_id, 0)
    return out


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
):
    budget = await uow.budgets.update_by_id(
        budget_id, **data.model_dump(exclude_unset=True)
    )

    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.BUDGET_UPDATED,
            resource_type=AuditResource.BUDGET,
            resource_id=budget.id,
            details={"budgeted": str(budget.budgeted)},
        ),
    )

    activity_map = await compute_activity(uow, budget.month, [budget.category_id])
    out = BudgetOut.model_validate(budget, from_attributes=True)
    out.activity = activity_map.get(budget.category_id, 0)
    return out


@router.post(
    "/copy",
    response_model=List[BudgetOut],
    dependencies=[require_create_budget],
)
async def copy_budget(
    data: BudgetCopyIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    from src.budget_allocation import service

    result = await service.copy_budget(data, uow)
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
    month: date = Query(..., description="Month to clear (yyyy-MM-dd)"),
):
    """Delete all budgets for a given month."""
    from src.constants import BRACKET_OPERATORS
    from src.schemas import QueryFilter

    filters = [
        QueryFilter(
            field_name="month", operation=BRACKET_OPERATORS["[eq]"], value=month
        )
    ]
    deleted_count = await uow.budgets.bulk_hard_delete(filters)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.BUDGET_CLEARED,
            resource_type=AuditResource.BUDGET,
            resource_id=None,
            details={
                "month": month.isoformat(),
                "count": deleted_count,
            },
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
):
    budget = await uow.budgets.get_by_id(budget_id)
    await uow.budgets.delete_by_id(budget_id)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.BUDGET_DELETED,
            resource_type=AuditResource.BUDGET,
            resource_id=budget_id,
            details={
                "month": budget.month.isoformat() if budget else None,
                "category_id": budget.category_id if budget else None,
            },
        ),
    )
