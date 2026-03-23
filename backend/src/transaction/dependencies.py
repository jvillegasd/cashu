"""Transaction domain filter sets."""

from typing import ClassVar

from src.schemas import BaseFilterSet, FilterField


class TransactionFilterSet(BaseFilterSet):
    date: ClassVar[FilterField] = FilterField(
        field_name="date", allowed_operators=["[eq]", "[gt]", "[lt]", "[ge]", "[le]"]
    )
    payee: ClassVar[FilterField] = FilterField(
        field_name="payee", allowed_operators=["[eq]", "[ilike]"]
    )
    is_income: ClassVar[FilterField] = FilterField(
        field_name="is_income", allowed_operators=["[eq]"]
    )
    account_id: ClassVar[FilterField] = FilterField(
        field_name="account_id", allowed_operators=["[eq]"]
    )
    category_id: ClassVar[FilterField] = FilterField(
        field_name="category_id", allowed_operators=["[eq]"]
    )
    recurrent_id: ClassVar[FilterField] = FilterField(
        field_name="recurrent_id",
        allowed_operators=["[eq]", "[is_null]", "[is_not_null]"],
    )
    amount: ClassVar[FilterField] = FilterField(
        field_name="amount", allowed_operators=["[eq]", "[gt]", "[lt]", "[ge]", "[le]"]
    )
