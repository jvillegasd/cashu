"""Budget allocation domain Pydantic schemas."""

from datetime import date
from typing import Optional

from pydantic import Field
from src.schemas import Schema, UTCDatetime


class BudgetCreateIn(Schema):
    month: date
    budgeted: float = 0
    category_id: int


class BudgetUpdateIn(Schema):
    budgeted: Optional[float] = None


class BudgetCopyIn(Schema):
    source_month: date
    target_month: date
    overwrite: bool = False


class BudgetOut(Schema):
    id: int
    month: date
    budgeted: float
    activity: float = Field(
        default=0, description="Computed sum of transactions for this category/month"
    )
    category_id: int
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None
