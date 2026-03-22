"""Budget allocation domain filter sets."""

from typing import ClassVar

from src.schemas import BaseFilterSet, FilterField


class BudgetFilterSet(BaseFilterSet):
    month: ClassVar[FilterField] = FilterField(
        field_name="month", allowed_operators=["[eq]", "[gt]", "[lt]", "[ge]", "[le]"]
    )
    category_id: ClassVar[FilterField] = FilterField(
        field_name="category_id", allowed_operators=["[eq]"]
    )
