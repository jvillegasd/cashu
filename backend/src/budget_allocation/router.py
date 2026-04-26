"""Budget allocation domain API endpoints."""

from datetime import date
from typing import Annotated, Dict, List

from fastapi import APIRouter, Depends, Query, status
from src.audit.constants import AuditAction, AuditResource
from src.audit.context import AuditContextDependency
from src.audit.service import log_audit_event
from src.auth.dependencies import verified_user
from src.auth.schemas import UserOut
from src.budget_allocation.schemas import (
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
from src.budget_allocation.service import (
    compute_activity,
    get_budget_settings,
    get_budget_summary,
    get_user_period_config,
    update_budget_settings,
)
from src.dependencies import (
    PaginationDependency,
    TenantableUnitOfWorkDependency,
    get_filters_with_filter_set,
)
from src.pagination import PaginationResponse
from src.schemas import QueryFilter

from .dependencies import (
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

BudgetFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(BudgetFilterSet))
]

router = APIRouter(prefix="/budgets", tags=["Budgets"])


@router.get(
    "/settings",
    response_model=BudgetSettingsOut,
    dependencies=[require_read_budget],
)
async def get_budget_settings_endpoint(
    uow: TenantableUnitOfWorkDependency,
    user: UserOut = Depends(verified_user),
) -> BudgetSettingsOut:
    return await get_budget_settings(user.id, uow)


@router.patch(
    "/settings",
    response_model=BudgetSettingsOut,
    dependencies=[require_update_budget],
)
async def update_budget_settings_endpoint(
    data: BudgetSettingsUpdateIn,
    uow: TenantableUnitOfWorkDependency,
    user: UserOut = Depends(verified_user),
) -> BudgetSettingsOut:
    return await update_budget_settings(user.id, data, uow)


@router.get(
    "",
    response_model=PaginationResponse[BudgetOut],
    dependencies=[require_read_budget],
)
async def list_budgets(
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
    filters: BudgetFiltersDep,
    user: UserOut = Depends(verified_user),
):
    result = await uow.budgets.find_all(
        filters=filters,
        pagination=pagination,
        sort_by=pagination.sort_by or "month",
        sort_order=pagination.sort_order,
    )

    from src.budget_allocation.periods import get_period_boundaries

    settings = await uow.user_settings.get_or_create_by_user_id(user.id)
    period_type, anchor, interval = await get_user_period_config(uow, user.id)

    # Compute activity from transactions in the user's primary currency
    if result.items:
        month = result.items[0].month
        category_ids = [b.category_id for b in result.items]
        period_start, period_end = get_period_boundaries(
            month, period_type, anchor, interval
        )
        activity_map = await compute_activity(
            uow,
            month,
            category_ids,
            primary_currency=settings.primary_currency,
            period_start=period_start,
            period_end=period_end,
        )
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
    user: UserOut = Depends(verified_user),
):
    """Complete budget summary with totals, activity split, and per-category data."""
    from src.budget_allocation.periods import get_period_boundaries

    settings = await uow.user_settings.get_or_create_by_user_id(user.id)
    period_type, anchor, interval = await get_user_period_config(uow, user.id)
    period_start, period_end = get_period_boundaries(
        month, period_type, anchor, interval
    )
    return await get_budget_summary(
        month,
        uow,
        primary_currency=settings.primary_currency,
        period_start=period_start,
        period_end=period_end,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
    )


@router.get(
    "/activity",
    response_model=Dict[int, float],
    dependencies=[require_read_budget],
)
async def get_month_activity(
    uow: TenantableUnitOfWorkDependency,
    month: date = Query(..., description="Month to compute activity for (yyyy-MM-dd)"),
    user: UserOut = Depends(verified_user),
):
    """Return transaction sums per category for all categories in a period."""
    from src.budget_allocation.periods import get_period_boundaries

    cats = await uow.categories.find_all()
    category_ids = [c.id for c in cats.items]
    settings = await uow.user_settings.get_or_create_by_user_id(user.id)
    period_type, anchor, interval = await get_user_period_config(uow, user.id)
    period_start, period_end = get_period_boundaries(
        month, period_type, anchor, interval
    )
    return await compute_activity(
        uow,
        month,
        category_ids,
        primary_currency=settings.primary_currency,
        period_start=period_start,
        period_end=period_end,
    )


@router.get(
    "/periods",
    dependencies=[require_read_budget],
)
async def list_budget_periods(
    uow: TenantableUnitOfWorkDependency,
    year: int = Query(..., description="Year to list periods for"),
    user: UserOut = Depends(verified_user),
):
    """Return all budget period boundaries for a given year."""
    from fastapi import HTTPException
    from src.budget_allocation.periods import list_periods_for_year

    period_type, anchor, interval = await get_user_period_config(uow, user.id)

    # Guard against legacy inconsistent state where a user has a
    # non-monthly period type saved without an anchor (which was
    # possible before the settings schema validator was added).
    # Return 422 instead of letting the ValueError from periods.py
    # escape as a 500.
    if period_type != "monthly" and anchor is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Budget period settings are incomplete: a non-monthly period "
                "type requires an anchor date. Please set one in Settings."
            ),
        )

    periods = list_periods_for_year(year, period_type, anchor, interval)
    return [
        {"period_start": s.isoformat(), "period_end": e.isoformat()} for s, e in periods
    ]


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
    """Contextual suggestions for setting a budget amount."""
    from src.budget_allocation.periods import get_period_boundaries
    from src.budget_allocation.service import get_budget_suggestions

    settings = await uow.user_settings.get_or_create_by_user_id(user.id)
    period_type, anchor, interval = await get_user_period_config(uow, user.id)
    period_start, period_end = get_period_boundaries(
        month, period_type, anchor, interval
    )
    return await get_budget_suggestions(
        month,
        category_id,
        uow,
        primary_currency=settings.primary_currency,
        period_start=period_start,
        period_end=period_end,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
        base_income=settings.base_income or "expected",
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
    from src.budget_allocation import service

    period_type, anchor, interval = await get_user_period_config(uow, user.id)
    budget, created = await service.upsert_budget(
        data.month,
        data.category_id,
        data.budgeted,
        uow,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
    )
    audit_action = AuditAction.BUDGET_CREATED if created else AuditAction.BUDGET_UPDATED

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

    from src.budget_allocation.periods import get_period_boundaries

    settings = await uow.user_settings.get_or_create_by_user_id(user.id)
    period_type, anchor, interval = await get_user_period_config(uow, user.id)
    period_start, period_end = get_period_boundaries(
        budget.month, period_type, anchor, interval
    )
    activity_map = await compute_activity(
        uow,
        budget.month,
        [budget.category_id],
        primary_currency=settings.primary_currency,
        period_start=period_start,
        period_end=period_end,
    )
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
    user: UserOut = Depends(verified_user),
):
    from src.budget_allocation import service
    from src.budget_allocation.periods import get_period_boundaries

    period_type, anchor, interval = await get_user_period_config(uow, user.id)
    budget = await service.update_budget_by_id(
        budget_id,
        data.budgeted,
        uow,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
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

    settings = await uow.user_settings.get_or_create_by_user_id(user.id)
    period_start, period_end = get_period_boundaries(
        budget.month, period_type, anchor, interval
    )
    activity_map = await compute_activity(
        uow,
        budget.month,
        [budget.category_id],
        primary_currency=settings.primary_currency,
        period_start=period_start,
        period_end=period_end,
    )
    out = BudgetOut.model_validate(budget, from_attributes=True)
    out.activity = activity_map.get(budget.category_id, 0)
    return out


@router.post(
    "/move",
    response_model=BudgetMoveOut,
    dependencies=[require_update_budget],
)
async def move_budget_endpoint(
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
    data: BudgetMoveIn = Depends(parsed_budget_move),
    user: UserOut = Depends(verified_user),
):
    """Move available budget from one category to another."""
    from src.budget_allocation import service

    if data.from_category_id == data.to_category_id:
        from fastapi import HTTPException

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Source and target categories must be different.",
        )

    from src.budget_allocation.periods import get_period_boundaries

    settings = await uow.user_settings.get_or_create_by_user_id(user.id)
    period_type, anchor, interval = await get_user_period_config(uow, user.id)
    period_start, period_end = get_period_boundaries(
        data.month, period_type, anchor, interval
    )
    from_new, to_new = await service.move_budget(
        month=data.month,
        from_category_id=data.from_category_id,
        to_category_id=data.to_category_id,
        amount=data.amount,
        uow=uow,
        primary_currency=settings.primary_currency,
        period_start=period_start,
        period_end=period_end,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
    )
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.BUDGET_UPDATED,
            resource_type=AuditResource.BUDGET,
            resource_id=None,
            details={
                "action": "move",
                "month": data.month.isoformat(),
                "from_category_id": data.from_category_id,
                "to_category_id": data.to_category_id,
                "amount": str(data.amount),
            },
        ),
    )
    return BudgetMoveOut(
        from_category_id=data.from_category_id,
        from_new_budgeted=from_new,
        to_category_id=data.to_category_id,
        to_new_budgeted=to_new,
        amount_moved=data.amount,
    )


@router.post(
    "/copy",
    response_model=List[BudgetOut],
    dependencies=[require_create_budget],
)
async def copy_budget(
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
    data: BudgetCopyIn = Depends(parsed_budget_copy),
    user: UserOut = Depends(verified_user),
):
    from src.budget_allocation import service

    period_type, anchor, interval = await get_user_period_config(uow, user.id)
    result = await service.copy_budget(
        data,
        uow,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
    )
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
    """Delete all budgets for a given month."""
    from src.budget_allocation import service

    period_type, anchor, interval = await get_user_period_config(uow, user.id)
    deleted_count = await service.clear_budgets_for_period(
        month,
        uow,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
    )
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
    user: UserOut = Depends(verified_user),
):
    from src.budget_allocation import service

    period_type, anchor, interval = await get_user_period_config(uow, user.id)
    budget = await service.delete_budget_by_id(
        budget_id,
        uow,
        period_type=period_type,
        anchor=anchor,
        interval=interval,
    )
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
