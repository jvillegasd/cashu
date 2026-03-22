"""Category domain filter sets."""

from typing import ClassVar

from src.schemas import BaseFilterSet, FilterField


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
