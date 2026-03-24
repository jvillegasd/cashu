"""Transaction domain Pydantic schemas."""

from datetime import date
from typing import Any, Optional

from pydantic import Field, model_validator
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
    account_name: str = ""
    category_name: Optional[str] = None
    category_group_name: Optional[str] = None
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None

    @model_validator(mode="before")
    @classmethod
    def extract_relation_names(cls, data: Any) -> Any:
        """Pull names from eagerly-loaded ORM relationships."""
        if not isinstance(data, dict):
            # from_attributes=True: data is the ORM object
            account = getattr(data, "account", None)
            category = getattr(data, "category", None)
            category_group = getattr(category, "category_group", None) if category else None
            # Set as dynamic attrs so Pydantic picks them up
            data.__dict__.setdefault("account_name", account.name if account else "")
            data.__dict__.setdefault("category_name", category.name if category else None)
            data.__dict__.setdefault(
                "category_group_name", category_group.name if category_group else None
            )
        return data
