"""Budget allocation domain Pydantic schemas."""

from datetime import date, datetime
from typing import Any, Optional

from pydantic import Field, ValidationInfo, model_validator
from pydantic_core import PydanticCustomError
from src.auth.constants import BudgetPeriodType
from src.budget_allocation.periods import get_period_boundaries
from src.schemas import Schema, UTCDatetime


def _expected_period_boundary(value: date, ctx: dict[str, Any]) -> date | None:
    """Return the period start for ``value`` per the user's config.

    Returns ``None`` when no usable context is present so the validator
    can stay a no-op during FastAPI's initial body parse — the route's
    dependency re-validates with full context before the handler runs.
    """
    period_type = ctx.get("period_type")
    if period_type is None:
        return None
    anchor = ctx.get("anchor")
    interval = ctx.get("interval", 1) or 1
    snapped, _ = get_period_boundaries(value, period_type, anchor, interval)
    return snapped


def _enforce_period_boundary(field_name: str, value: date, ctx: dict[str, Any]) -> None:
    expected = _expected_period_boundary(value, ctx)
    if expected is None or expected == value:
        return
    raise PydanticCustomError(
        "period_boundary",
        "{field} {value} does not match the user's period boundary "
        "(expected {expected})",
        {
            "field": field_name,
            "value": value.isoformat(),
            "expected": expected.isoformat(),
        },
    )


class BudgetCreateIn(Schema):
    month: date
    budgeted: float = 0
    category_id: int

    @model_validator(mode="after")
    def _month_must_match_period_boundary(
        self, info: ValidationInfo
    ) -> "BudgetCreateIn":
        ctx = info.context or {}
        if ctx:
            _enforce_period_boundary("month", self.month, ctx)
        return self


class BudgetUpdateIn(Schema):
    budgeted: Optional[float] = None


class BudgetCopyIn(Schema):
    source_month: date
    target_month: date
    overwrite: bool = False

    @model_validator(mode="after")
    def _months_must_match_period_boundary(
        self, info: ValidationInfo
    ) -> "BudgetCopyIn":
        ctx = info.context or {}
        if ctx:
            _enforce_period_boundary("source_month", self.source_month, ctx)
            _enforce_period_boundary("target_month", self.target_month, ctx)
        return self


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

    @model_validator(mode="after")
    def _month_must_match_period_boundary(self, info: ValidationInfo) -> "BudgetMoveIn":
        ctx = info.context or {}
        if ctx:
            _enforce_period_boundary("month", self.month, ctx)
        return self


class BudgetMoveOut(Schema):
    """Result of a budget move operation."""

    from_category_id: int
    from_new_budgeted: float
    to_category_id: int
    to_new_budgeted: float
    amount_moved: float


class BudgetSettingsOut(Schema):
    """User-owned budget period settings."""

    budget_period_type: BudgetPeriodType
    budget_period_anchor: UTCDatetime | None = None
    budget_period_interval: int = Field(ge=1)


class BudgetSettingsUpdateIn(Schema):
    """Create or update the authenticated user's budget period settings."""

    budget_period_type: BudgetPeriodType | None = None
    budget_period_anchor: datetime | None = None
    budget_period_interval: int | None = Field(default=None, ge=1, le=365)

    @model_validator(mode="after")
    def validate_period_anchor_required(self) -> "BudgetSettingsUpdateIn":
        fields_set = self.model_fields_set
        if (
            "budget_period_type" in fields_set
            and self.budget_period_type
            and self.budget_period_type != BudgetPeriodType.MONTHLY
        ):
            has_anchor = (
                "budget_period_anchor" in fields_set
                and self.budget_period_anchor is not None
            )
            if not has_anchor:
                raise ValueError(
                    "budget_period_anchor is required when setting a non-monthly "
                    "budget period type."
                )
        return self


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
