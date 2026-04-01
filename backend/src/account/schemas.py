"""Account domain Pydantic schemas."""

from datetime import date
from typing import Literal, Optional

from pydantic import Field
from src.schemas import Schema, UTCDatetime


class AccountCreateIn(Schema):
    name: str = Field(min_length=1, max_length=255)
    type: str = Field(pattern=r"^(cash|credit|investment|loan)$")
    balance: float = 0
    currency: str = Field(default="USD", max_length=3)
    status: str = Field(default="active", pattern=r"^(active|closed)$")


class AccountUpdateIn(Schema):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    type: Optional[str] = Field(None, pattern=r"^(cash|credit|investment|loan)$")
    balance: Optional[float] = None
    currency: Optional[str] = Field(None, max_length=3)
    status: Optional[str] = Field(None, pattern=r"^(active|closed)$")
    is_default: Optional[bool] = None


class AccountOut(Schema):
    id: int
    name: str
    type: str
    balance: float
    currency: str
    status: str
    is_default: bool
    closed_at: Optional[UTCDatetime] = None
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None


class AccountCloseIn(Schema):
    closed_at: date
    mode: Literal["transfer", "delete"]
    target_account_id: Optional[int] = None


class AccountClosePreviewOut(Schema):
    transactions_count: int
    recurrent_count: int


class AccountCloseOut(Schema):
    account: AccountOut
    transferred_transactions: int
    transferred_recurrent: int
    deleted_transactions: int
    deleted_recurrent: int


class AccountDeleteIn(Schema):
    mode: Literal["transfer", "delete"]
    target_account_id: Optional[int] = None


class AccountDeletePreviewOut(Schema):
    transactions_count: int
    recurrent_count: int


class AccountDeleteOut(Schema):
    transferred_transactions: int
    transferred_recurrent: int
    deleted_transactions: int
    deleted_recurrent: int
