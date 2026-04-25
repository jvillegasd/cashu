"""Budget allocation domain filter sets and RBAC dependencies."""

import json
from datetime import date
from typing import ClassVar, TypeVar

from fastapi import Depends, HTTPException, status
from pydantic import ValidationError
from src.auth.dependencies import verified_user
from src.auth.schemas import UserOut
from src.budget_allocation.constants import (
    CREATE_BUDGET_PERMISSION,
    DELETE_BUDGET_PERMISSION,
    READ_BUDGET_PERMISSION,
    UPDATE_BUDGET_PERMISSION,
)
from src.budget_allocation.schemas import (
    BudgetCopyIn,
    BudgetCreateIn,
    BudgetMoveIn,
)
from src.budget_allocation.service import get_user_period_config
from src.dependencies import TenantableUnitOfWorkDependency
from src.schemas import BaseFilterSet, FilterField, Schema
from src.security.dependencies import RBACAuthorizer


class BudgetFilterSet(BaseFilterSet):
    month: ClassVar[FilterField] = FilterField(
        field_name="month", allowed_operators=["[eq]", "[gt]", "[lt]", "[ge]", "[le]"]
    )
    category_id: ClassVar[FilterField] = FilterField(
        field_name="category_id", allowed_operators=["[eq]"]
    )


require_read_budget = Depends(RBACAuthorizer(READ_BUDGET_PERMISSION))
require_create_budget = Depends(RBACAuthorizer(CREATE_BUDGET_PERMISSION))
require_update_budget = Depends(RBACAuthorizer(UPDATE_BUDGET_PERMISSION))
require_delete_budget = Depends(RBACAuthorizer(DELETE_BUDGET_PERMISSION))


T = TypeVar("T", bound=Schema)


async def _build_period_context(
    uow: TenantableUnitOfWorkDependency, user_id: int
) -> dict[str, object]:
    period_type, anchor, interval = await get_user_period_config(uow, user_id)
    return {
        "period_type": period_type,
        "anchor": anchor,
        "interval": interval,
    }


def _revalidate_with_period_context(
    cls: type[T], payload: T, context: dict[str, object]
) -> T:
    try:
        return cls.model_validate(payload.model_dump(), context=context)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=json.loads(exc.json(include_url=False)),
        )


async def parsed_budget_create(
    payload: BudgetCreateIn,
    uow: TenantableUnitOfWorkDependency,
    user: UserOut = Depends(verified_user),
) -> BudgetCreateIn:
    """Re-validate ``BudgetCreateIn`` with the user's period config."""
    context = await _build_period_context(uow, user.id)
    return _revalidate_with_period_context(BudgetCreateIn, payload, context)


async def parsed_budget_copy(
    payload: BudgetCopyIn,
    uow: TenantableUnitOfWorkDependency,
    user: UserOut = Depends(verified_user),
) -> BudgetCopyIn:
    """Re-validate ``BudgetCopyIn`` source/target months against the user's grid."""
    context = await _build_period_context(uow, user.id)
    return _revalidate_with_period_context(BudgetCopyIn, payload, context)


async def parsed_budget_move(
    payload: BudgetMoveIn,
    uow: TenantableUnitOfWorkDependency,
    user: UserOut = Depends(verified_user),
) -> BudgetMoveIn:
    """Re-validate ``BudgetMoveIn`` month against the user's period grid."""
    context = await _build_period_context(uow, user.id)
    return _revalidate_with_period_context(BudgetMoveIn, payload, context)


async def parsed_budget_clear_month(
    uow: TenantableUnitOfWorkDependency,
    month: date,
    user: UserOut = Depends(verified_user),
) -> date:
    """Snap-and-validate the ``month`` query param for DELETE /budgets/clear."""
    context = await _build_period_context(uow, user.id)
    period_type = context["period_type"]
    if period_type is None:
        return month
    from src.budget_allocation.periods import get_period_boundaries

    snapped, _ = get_period_boundaries(
        month,
        period_type,  # type: ignore[arg-type]
        context["anchor"],  # type: ignore[arg-type]
        context["interval"] or 1,  # type: ignore[operator]
    )
    if snapped != month:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=[
                {
                    "type": "period_boundary",
                    "loc": ["query", "month"],
                    "msg": (
                        f"month {month.isoformat()} does not match the user's "
                        f"period boundary (expected {snapped.isoformat()})"
                    ),
                    "input": month.isoformat(),
                    "ctx": {
                        "field": "month",
                        "value": month.isoformat(),
                        "expected": snapped.isoformat(),
                    },
                }
            ],
        )
    return month
