"""Account domain Pydantic schemas."""

from typing import Optional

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


class AccountOut(Schema):
    id: int
    name: str
    type: str
    balance: float
    currency: str
    status: str
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None
