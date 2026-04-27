"""Budget domain Pydantic schemas."""

from datetime import date
from decimal import Decimal
from typing import Any, Optional

from pydantic import Field, ValidationInfo, field_validator, model_validator
from pydantic_core import PydanticCustomError
from src.budget.constants import BudgetRolloverType
from src.budget.periods import get_period_boundaries
from src.schemas import Schema, UTCDatetime


def _expected_period_boundary(value: date, ctx: dict[str, Any]) -> date | None:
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
        "{field} {value} does not match the budget period boundary "
        "(expected {expected})",
        {
            "field": field_name,
            "value": value.isoformat(),
            "expected": expected.isoformat(),
        },
    )


class BudgetCreateIn(Schema):
    month: date
    budgeted: Decimal = Decimal("0")
    category_id: int

    @model_validator(mode="after")
    def _month_must_match_period_boundary(
        self, info: ValidationInfo
    ) -> "BudgetCreateIn":
        if info.context:
            _enforce_period_boundary("month", self.month, info.context)
        return self


class BudgetUpdateIn(Schema):
    budgeted: Optional[Decimal] = None


class BudgetCopyIn(Schema):
    source_month: date
    target_month: date
    overwrite: bool = False

    @model_validator(mode="after")
    def _months_must_match_period_boundary(
        self, info: ValidationInfo
    ) -> "BudgetCopyIn":
        if info.context:
            _enforce_period_boundary("source_month", self.source_month, info.context)
            _enforce_period_boundary("target_month", self.target_month, info.context)
        return self


class BudgetSummaryTotals(Schema):
    budgeted: float = 0
    activity: float = 0
    available: float = 0
    carryover: float = 0
    recurring_activity: float = 0
    other_activity: float = 0


class BudgetSummaryCategoryInfo(Schema):
    id: int
    name: str
    group_id: int | None = None
    group_name: str | None = None
    is_income: bool = False


class BudgetSummaryCategoryTotals(Schema):
    budget_id: int | None = None
    budgeted: float = 0
    activity: float = 0
    available: float = 0
    carryover: float = 0
    recurring_activity: float = 0
    other_activity: float = 0


class BudgetSummaryCategory(Schema):
    category: BudgetSummaryCategoryInfo
    totals: BudgetSummaryCategoryTotals


class BudgetSummaryOut(Schema):
    month: date
    period_start: date | None = None
    period_end: date | None = None
    totals: dict[str, BudgetSummaryTotals]
    categories: list[BudgetSummaryCategory]
    general_pool_carryover: float = 0


class BudgetMoveIn(Schema):
    month: date
    from_category_id: int
    to_category_id: int
    amount: Decimal = Field(gt=0, description="Amount to move")

    @model_validator(mode="after")
    def _month_must_match_period_boundary(self, info: ValidationInfo) -> "BudgetMoveIn":
        if info.context:
            _enforce_period_boundary("month", self.month, info.context)
        return self


class BudgetMoveOut(Schema):
    from_category_id: int
    from_new_budgeted: float
    to_category_id: int
    to_new_budgeted: float
    amount_moved: float


class BudgetSuggestionsOut(Schema):
    previous_budgeted: float | None = None
    previous_activity: float | None = None
    average_activity_3m: float | None = None
    recurring_total: float | None = None
    left_to_budget: float = 0


class BudgetOut(Schema):
    id: int
    month: date
    budgeted: float
    activity: float = 0
    category_id: int
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None


class BudgetSettingsOut(Schema):
    id: int
    tenant_id: int
    name: str
    period_type: str
    period_anchor: date | None = None
    period_interval: int
    base_income_mode: str
    starts_on: date
    primary_currency: str
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None


class BudgetSettingsUpdateIn(Schema):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    period_type: str | None = Field(default=None, pattern="^(monthly|days)$")
    period_anchor: date | None = None
    period_interval: int | None = Field(default=None, ge=1, le=365)
    base_income_mode: str | None = Field(
        default=None, pattern="^(expected|current|larger)$"
    )

    @model_validator(mode="after")
    def validate_period_anchor_required(self) -> "BudgetSettingsUpdateIn":
        if self.period_type == "days" and self.period_anchor is None:
            raise ValueError("period_anchor is required for days period type")
        return self


class BudgetCategoryOut(Schema):
    id: int
    budget_id: int
    category_id: int
    rollover_type: str = BudgetRolloverType.NONE
    rollover_start_period_id: int | None = None
    display_order: int = 0
    is_active: bool = True
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None


class BudgetCategoryCreateIn(Schema):
    category_id: int
    rollover_type: str = BudgetRolloverType.NONE
    rollover_start_period: date | None = None
    display_order: int = 0
    is_active: bool = True

    @field_validator("rollover_type")
    @classmethod
    def validate_rollover_type(cls, value: str) -> str:
        if value not in {BudgetRolloverType.NONE, BudgetRolloverType.ENABLED}:
            raise ValueError("rollover_type must be 'none' or 'enabled'")
        return value


class BudgetCategoryUpdateIn(Schema):
    rollover_type: str | None = None
    rollover_start_period: date | None = None
    display_order: int | None = None
    is_active: bool | None = None

    @field_validator("rollover_type")
    @classmethod
    def validate_rollover_type(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if value not in {BudgetRolloverType.NONE, BudgetRolloverType.ENABLED}:
            raise ValueError("rollover_type must be 'none' or 'enabled'")
        return value
