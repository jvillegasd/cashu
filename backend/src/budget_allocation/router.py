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
    BudgetSuggestionsOut,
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
    user: UserOut = Depends(verified_user),
):
    result = await uow.budgets.find_all(
        filters=filters,
        pagination=pagination,
        sort_by=pagination.sort_by or "month",
        sort_order=pagination.sort_order,
    )

    settings = await uow.user_settings.get_or_create_by_user_id(user.id)

    # Compute activity from transactions in the user's primary currency
    if result.items:
        month = result.items[0].month
        category_ids = [b.category_id for b in result.items]
        activity_map = await compute_activity(
            uow, month, category_ids, primary_currency=settings.primary_currency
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
    settings = await uow.user_settings.get_or_create_by_user_id(user.id)
    return await get_budget_summary(
        month, uow, primary_currency=settings.primary_currency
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
    """Return transaction sums per category for all categories in a month."""
    cats = await uow.categories.find_all()
    category_ids = [c.id for c in cats.items]
    settings = await uow.user_settings.get_or_create_by_user_id(user.id)
    return await compute_activity(
        uow, month, category_ids, primary_currency=settings.primary_currency
    )


@router.get(
    "/periods",
    dependencies=[require_read_budget],
)
async def list_budget_periods(
    uow: TenantableUnitOfWorkDependency,
    year: int = Query(..., description="Year to list periods for"),
):
    """Return all budget period boundaries for a given year."""
    from datetime import date as date_type

    from fastapi import HTTPException

    from src.budget_allocation.periods import list_periods_for_year

    # Get user's period settings
    user_setting = None
    try:
        user_id = None
        if hasattr(uow, "_user_id"):
            user_id = uow._user_id  # noqa: SLF001
        if user_id:
            user_setting = await uow.user_settings.get_by_user_id(user_id)
    except Exception:
        pass

    period_type = "monthly"
    anchor: date_type | None = None
    interval = 1
    if user_setting:
        period_type = user_setting.budget_period_type or "monthly"
        if user_setting.budget_period_anchor:
            raw = user_setting.budget_period_anchor
            anchor = raw.date() if hasattr(raw, "date") else raw
        interval = user_setting.budget_period_interval or 1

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
    from src.budget_allocation.service import get_budget_suggestions

    settings = await uow.user_settings.get_or_create_by_user_id(user.id)
    return await get_budget_suggestions(
        month, category_id, uow, primary_currency=settings.primary_currency
    )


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
    user: UserOut = Depends(verified_user),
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

    settings = await uow.user_settings.get_or_create_by_user_id(user.id)
    activity_map = await compute_activity(
        uow,
        budget.month,
        [budget.category_id],
        primary_currency=settings.primary_currency,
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

    settings = await uow.user_settings.get_or_create_by_user_id(user.id)
    activity_map = await compute_activity(
        uow,
        budget.month,
        [budget.category_id],
        primary_currency=settings.primary_currency,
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
    data: BudgetMoveIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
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

    settings = await uow.user_settings.get_or_create_by_user_id(user.id)
    from_new, to_new = await service.move_budget(
        month=data.month,
        from_category_id=data.from_category_id,
        to_category_id=data.to_category_id,
        amount=data.amount,
        uow=uow,
        primary_currency=settings.primary_currency,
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
