"""Transaction domain Pydantic schemas."""

from datetime import date
from typing import Optional

from pydantic import Field
from src.schemas import Schema, UTCDatetime


class TransactionCreateIn(Schema):
    date: date
    payee: str = Field(min_length=1, max_length=255)
    amount: float
    currency: str = Field(default="USD", max_length=3)
    notes: str = Field(default="", max_length=1000)
    is_income: bool = False
    account_id: int
    category_id: Optional[int] = None
    recurrent_id: Optional[int] = None


class TransactionUpdateIn(Schema):
    date: Optional[date] = None
    payee: Optional[str] = Field(None, min_length=1, max_length=255)
    amount: Optional[float] = None
    currency: Optional[str] = Field(None, max_length=3)
    notes: Optional[str] = Field(None, max_length=1000)
    is_income: Optional[bool] = None
    account_id: Optional[int] = None
    category_id: Optional[int] = None
    recurrent_id: Optional[int] = None


class _AccountRef(Schema):
    id: int
    name: str


class _CategoryRef(Schema):
    id: int
    name: str
    category_group: Optional["_CategoryGroupRef"] = None


class _CategoryGroupRef(Schema):
    id: int
    name: str


class TransactionOut(Schema):
    id: int
    date: date
    payee: str
    amount: float
    currency: str
    notes: str
    is_income: bool
    account_id: int
    category_id: Optional[int] = None
    recurrent_id: Optional[int] = None
    account: _AccountRef
    category: Optional[_CategoryRef] = None
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None
