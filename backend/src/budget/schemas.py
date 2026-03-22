"""Budget domain Pydantic schemas."""

from datetime import date
from typing import Optional

from pydantic import Field
from src.schemas import Schema, UTCDatetime


# ─── Account ───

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


# ─── Category Group ───

class CategoryGroupCreateIn(Schema):
    name: str = Field(min_length=1, max_length=255)
    description: str = Field(default="", max_length=500)
    treat_as_income: bool = False
    hidden: bool = False


class CategoryGroupUpdateIn(Schema):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=500)
    treat_as_income: Optional[bool] = None
    hidden: Optional[bool] = None


class CategoryGroupOut(Schema):
    id: int
    name: str
    description: str
    treat_as_income: bool
    hidden: bool
    categories: list["CategoryOut"] = []
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None


# ─── Category ───

class CategoryCreateIn(Schema):
    name: str = Field(min_length=1, max_length=255)
    description: str = Field(default="", max_length=500)
    treat_as_income: bool = False
    hidden: bool = False
    category_group_id: Optional[int] = None


class CategoryUpdateIn(Schema):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=500)
    treat_as_income: Optional[bool] = None
    hidden: Optional[bool] = None
    category_group_id: Optional[int] = None


class CategoryOut(Schema):
    id: int
    name: str
    description: str
    treat_as_income: bool
    hidden: bool
    category_group_id: Optional[int] = None
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None


# ─── Recurrent Transaction ───

class RecurrentTransactionCreateIn(Schema):
    merchant: str = Field(min_length=1, max_length=255)
    cadence: str = Field(pattern=r"^(weekly|monthly|quarterly|yearly)$")
    next_billing_date: date
    expected_amount: float
    currency: str = Field(default="USD", max_length=3)
    status: str = Field(default="active", pattern=r"^(active|pending)$")
    category_id: Optional[int] = None
    account_id: Optional[int] = None
    description: str = Field(default="", max_length=500)
    notes: str = Field(default="", max_length=1000)
    last_day_of_month: bool = False
    start_month: Optional[date] = None
    end_month: Optional[date] = None


class RecurrentTransactionUpdateIn(Schema):
    merchant: Optional[str] = Field(None, min_length=1, max_length=255)
    cadence: Optional[str] = Field(None, pattern=r"^(weekly|monthly|quarterly|yearly)$")
    next_billing_date: Optional[date] = None
    expected_amount: Optional[float] = None
    currency: Optional[str] = Field(None, max_length=3)
    status: Optional[str] = Field(None, pattern=r"^(active|pending)$")
    category_id: Optional[int] = None
    account_id: Optional[int] = None
    description: Optional[str] = Field(None, max_length=500)
    notes: Optional[str] = Field(None, max_length=1000)
    last_day_of_month: Optional[bool] = None
    start_month: Optional[date] = None
    end_month: Optional[date] = None


class RecurrentTransactionOut(Schema):
    id: int
    merchant: str
    cadence: str
    next_billing_date: date
    expected_amount: float
    currency: str
    status: str
    category_id: Optional[int] = None
    account_id: Optional[int] = None
    description: str
    notes: str
    last_day_of_month: bool
    start_month: Optional[date] = None
    end_month: Optional[date] = None
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None


# ─── Transaction ───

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
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None


# ─── Budget ───

class BudgetCreateIn(Schema):
    month: date
    budgeted: float = 0
    category_id: int


class BudgetUpdateIn(Schema):
    budgeted: Optional[float] = None
    activity: Optional[float] = None
    available: Optional[float] = None


class BudgetCopyIn(Schema):
    source_month: date
    target_month: date
    overwrite: bool = False


class BudgetOut(Schema):
    id: int
    month: date
    budgeted: float
    activity: float
    available: float
    category_id: int
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None
