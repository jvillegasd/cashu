"""Recurrent transaction domain Pydantic schemas."""

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field
from src.schemas import Schema, UTCDatetime


class RecurrentTransactionCreateIn(Schema):
    merchant: str = Field(min_length=1, max_length=255)
    cadence: str = Field(pattern=r"^(weekly|monthly|quarterly|yearly)$")
    anchor_date: date
    expected_amount: float
    currency: str = Field(default="USD", max_length=3)
    status: str = Field(default="active", pattern=r"^(active|pending)$")
    category_id: int
    account_id: int
    description: str = Field(default="", max_length=500)
    notes: str = Field(default="", max_length=1000)
    start_date: date
    end_date: Optional[date] = None


class RecurrentTransactionUpdateIn(Schema):
    merchant: Optional[str] = Field(None, min_length=1, max_length=255)
    cadence: Optional[str] = Field(None, pattern=r"^(weekly|monthly|quarterly|yearly)$")
    anchor_date: Optional[date] = None
    expected_amount: Optional[float] = None
    currency: Optional[str] = Field(None, max_length=3)
    status: Optional[str] = Field(None, pattern=r"^(active|pending)$")
    category_id: Optional[int] = None
    account_id: Optional[int] = None
    description: Optional[str] = Field(None, max_length=500)
    notes: Optional[str] = Field(None, max_length=1000)
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class CycleOut(BaseModel):
    billing_date: date
    cycle_start: date
    cycle_end: date
    is_paid: bool = False
    transaction_id: Optional[int] = None


class RecurrentBurnOut(Schema):
    total_income: float
    total_expenses: float
    current_month_paid: float
    previous_month_paid: float


class RecurrentTransactionOut(Schema):
    id: int
    merchant: str
    cadence: str
    anchor_date: date
    expected_amount: float
    currency: str
    status: str
    category_id: Optional[int] = None
    account_id: Optional[int] = None
    description: str
    notes: str
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    cycles: list[CycleOut] = []
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None
