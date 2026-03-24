from datetime import date
from typing import Optional

from pydantic import BaseModel


class ExpenseGroupOut(BaseModel):
    group: str
    amount: float
    percent_total: int


class PeriodSummaryOut(BaseModel):
    income_earned: float
    income_projected: float
    income_remaining: float
    expenses_recurring: float
    expenses_other: float
    current_net: float
    projected_net: float
    expenses_by_group: list[ExpenseGroupOut] = []


class BreakdownItemOut(BaseModel):
    category: str
    actual: float
    budgeted: float
    percent_total: int


class BreakdownOut(BaseModel):
    income: list[BreakdownItemOut]
    expenses: list[BreakdownItemOut]


class UpcomingPaymentOut(BaseModel):
    id: int
    name: str
    date: date
    amount: float
    is_income: bool
    label: Optional[str] = None
