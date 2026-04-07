"""Budget allocation domain filter sets and RBAC dependencies."""

from typing import ClassVar

from fastapi import Depends
from src.budget_allocation.constants import (
    CREATE_BUDGET_PERMISSION,
    DELETE_BUDGET_PERMISSION,
    READ_BUDGET_PERMISSION,
    UPDATE_BUDGET_PERMISSION,
)
from src.schemas import BaseFilterSet, FilterField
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
