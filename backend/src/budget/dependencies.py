"""Budget domain filter sets."""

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
        field_name="recurrent_id", allowed_operators=["[eq]", "[is_null]", "[is_not_null]"]
    )
    amount: ClassVar[FilterField] = FilterField(
        field_name="amount", allowed_operators=["[eq]", "[gt]", "[lt]", "[ge]", "[le]"]
    )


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


class BudgetFilterSet(BaseFilterSet):
    month: ClassVar[FilterField] = FilterField(
        field_name="month", allowed_operators=["[eq]", "[gt]", "[lt]", "[ge]", "[le]"]
    )
    category_id: ClassVar[FilterField] = FilterField(
        field_name="category_id", allowed_operators=["[eq]"]
    )
