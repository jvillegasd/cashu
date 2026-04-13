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


class BudgetSummaryTotals(Schema):
    """Aggregated totals for inflow or outflow."""

    budgeted: float = 0
    activity: float = 0
    available: float = 0
    carryover: float = 0
    recurring_activity: float = 0
    other_activity: float = 0


class BudgetSummaryCategoryInfo(Schema):
    """Category metadata within a budget summary."""

    id: int
    name: str
    group_id: int | None = None
    group_name: str | None = None
    is_income: bool = False


class BudgetSummaryCategoryTotals(Schema):
    """Per-category budget totals."""

    budget_id: int | None = None
    budgeted: float = 0
    activity: float = 0
    available: float = 0
    carryover: float = 0
    recurring_activity: float = 0
    other_activity: float = 0


class BudgetSummaryCategory(Schema):
    """Per-category budget summary entry."""

    category: BudgetSummaryCategoryInfo
    totals: BudgetSummaryCategoryTotals


class BudgetSummaryOut(Schema):
    """Complete budget summary for a period (or calendar month)."""

    month: date
    period_start: date | None = None
    period_end: date | None = None
    totals: dict[str, BudgetSummaryTotals]
    categories: list[BudgetSummaryCategory]
    general_pool_carryover: float = 0


class BudgetMoveIn(Schema):
    """Move available budget between two outflow categories."""

    month: date
    from_category_id: int
    to_category_id: int
    amount: float = Field(gt=0, description="Amount to move (must be positive)")


class BudgetMoveOut(Schema):
    """Result of a budget move operation."""

    from_category_id: int
    from_new_budgeted: float
    to_category_id: int
    to_new_budgeted: float
    amount_moved: float


class BudgetSuggestionsOut(Schema):
    """Contextual suggestions for setting a budget amount."""

    previous_budgeted: float | None = None
    previous_activity: float | None = None
    average_activity_3m: float | None = None
    recurring_total: float | None = None
    left_to_budget: float = 0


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
