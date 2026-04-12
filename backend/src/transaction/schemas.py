"""Transaction domain Pydantic schemas."""

from datetime import date as Date
from typing import ClassVar, Optional

from pydantic import Field
from src.schemas import BaseFilterSet, FilterField, Schema, UTCDatetime


class TransactionFilterSet(BaseFilterSet):
    date: ClassVar[FilterField] = FilterField(
        field_name="date", allowed_operators=["[eq]", "[gt]", "[lt]", "[ge]", "[le]"]
    )
    payee: ClassVar[FilterField] = FilterField(
        field_name="payee", allowed_operators=["[eq]", "[ilike]"]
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


class TransactionCreateIn(Schema):
    date: Date
    payee: str = Field(min_length=1, max_length=255)
    amount: float
    currency: str = Field(default="USD", max_length=3)
    notes: str = Field(default="", max_length=1000)
    account_id: int
    category_id: Optional[int] = None
    recurrent_id: Optional[int] = None


class TransactionUpdateIn(Schema):
    date: Optional[Date] = None
    payee: Optional[str] = Field(None, min_length=1, max_length=255)
    amount: Optional[float] = None
    currency: Optional[str] = Field(None, max_length=3)
    notes: Optional[str] = Field(None, max_length=1000)
    account_id: Optional[int] = None
    category_id: Optional[int] = None
    recurrent_id: Optional[int] = None


class _AccountRef(Schema):
    id: int
    name: str


class _CategoryRef(Schema):
    id: int
    name: str
    treat_as_income: bool = False
    hidden: bool = False
    category_group: Optional["_CategoryGroupRef"] = None


class _CategoryGroupRef(Schema):
    id: int
    name: str
    treat_as_income: bool = False
    hidden: bool = False


class _RecurrentRef(Schema):
    id: int
    merchant: str
    cadence: str
    expected_amount: float


class TransactionOut(Schema):
    id: int
    date: Date
    payee: str
    amount: float
    currency: str
    notes: str
    account_id: int
    category_id: Optional[int] = None
    recurrent_id: Optional[int] = None
    exchange_rate_id: Optional[int] = None
    exchange_rate_value: Optional[float] = None
    account: _AccountRef
    category: Optional[_CategoryRef] = None
    recurrent: Optional[_RecurrentRef] = None
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None


class ImportRowError(Schema):
    row: int
    reason: str


class ImportResult(Schema):
    imported: int
    skipped: int
    errors: list[ImportRowError]
