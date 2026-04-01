"""Account domain filter sets."""

from typing import ClassVar

from src.schemas import BaseFilterSet, FilterField


class AccountFilterSet(BaseFilterSet):
    name: ClassVar[FilterField] = FilterField(
        field_name="name", allowed_operators=["[eq]", "[ilike]"]
    )
    type: ClassVar[FilterField] = FilterField(
        field_name="type", allowed_operators=["[eq]", "[in]"]
    )
    status: ClassVar[FilterField] = FilterField(
        field_name="status", allowed_operators=["[eq]"]
    )
    currency: ClassVar[FilterField] = FilterField(
        field_name="currency", allowed_operators=["[eq]"]
    )
    is_default: ClassVar[FilterField] = FilterField(
        field_name="is_default", allowed_operators=["[eq]"]
    )
