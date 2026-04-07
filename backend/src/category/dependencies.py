"""Category domain filter sets and RBAC dependencies."""

from typing import ClassVar

from fastapi import Depends
from src.category.constants import (
    CREATE_CATEGORY_PERMISSION,
    DELETE_CATEGORY_PERMISSION,
    READ_CATEGORY_PERMISSION,
    UPDATE_CATEGORY_PERMISSION,
)
from src.schemas import BaseFilterSet, FilterField
from src.security.dependencies import RBACAuthorizer


class CategoryFilterSet(BaseFilterSet):
    name: ClassVar[FilterField] = FilterField(
        field_name="name", allowed_operators=["[eq]", "[ilike]"]
    )
    treat_as_income: ClassVar[FilterField] = FilterField(
        field_name="treat_as_income", allowed_operators=["[eq]"]
    )
    hidden: ClassVar[FilterField] = FilterField(
        field_name="hidden", allowed_operators=["[eq]"]
    )
    category_group_id: ClassVar[FilterField] = FilterField(
        field_name="category_group_id", allowed_operators=["[eq]", "[is_null]"]
    )


class CategoryGroupFilterSet(BaseFilterSet):
    name: ClassVar[FilterField] = FilterField(
        field_name="name", allowed_operators=["[eq]", "[ilike]"]
    )
    treat_as_income: ClassVar[FilterField] = FilterField(
        field_name="treat_as_income", allowed_operators=["[eq]"]
    )
    hidden: ClassVar[FilterField] = FilterField(
        field_name="hidden", allowed_operators=["[eq]"]
    )


require_read_category = Depends(RBACAuthorizer(READ_CATEGORY_PERMISSION))
require_create_category = Depends(RBACAuthorizer(CREATE_CATEGORY_PERMISSION))
require_update_category = Depends(RBACAuthorizer(UPDATE_CATEGORY_PERMISSION))
require_delete_category = Depends(RBACAuthorizer(DELETE_CATEGORY_PERMISSION))
