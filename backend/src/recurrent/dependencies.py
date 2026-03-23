"""Recurrent transaction domain filter sets."""

from typing import ClassVar

from src.schemas import BaseFilterSet, FilterField


class RecurrentTransactionFilterSet(BaseFilterSet):
    merchant: ClassVar[FilterField] = FilterField(
        field_name="merchant", allowed_operators=["[eq]", "[ilike]"]
    )
    cadence: ClassVar[FilterField] = FilterField(
        field_name="cadence", allowed_operators=["[eq]", "[in]"]
    )
    status: ClassVar[FilterField] = FilterField(
        field_name="status", allowed_operators=["[eq]"]
    )
    category_id: ClassVar[FilterField] = FilterField(
        field_name="category_id", allowed_operators=["[eq]"]
    )
    account_id: ClassVar[FilterField] = FilterField(
        field_name="account_id", allowed_operators=["[eq]"]
    )
    next_billing_date: ClassVar[FilterField] = FilterField(
        field_name="next_billing_date",
        allowed_operators=["[eq]", "[gt]", "[lt]", "[ge]", "[le]"],
    )
