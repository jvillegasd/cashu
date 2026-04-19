"""Category domain Pydantic schemas."""

from datetime import date
from typing import Optional

from pydantic import Field, field_validator, model_validator
from src.category.constants import RolloverType
from src.schemas import Schema, UTCDatetime


def _normalize_to_first_of_month(v: date | None) -> date | None:
    if v is None:
        return None
    return v.replace(day=1)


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


class CategoryOut(Schema):
    id: int
    name: str
    description: str
    treat_as_income: bool
    hidden: bool
    category_group_id: Optional[int] = None
    rollover_type: str = "none"
    rollover_start_month: Optional[date] = None
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None


class CategoryGroupOut(Schema):
    id: int
    name: str
    description: str
    treat_as_income: bool
    hidden: bool
    categories: list[CategoryOut] = []
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None


class CategoryCreateIn(Schema):
    name: str = Field(min_length=1, max_length=255)
    description: str = Field(default="", max_length=500)
    treat_as_income: bool = False
    hidden: bool = False
    category_group_id: Optional[int] = None
    rollover_type: RolloverType = RolloverType.NONE
    rollover_start_month: Optional[date] = None

    @field_validator("rollover_start_month")
    @classmethod
    def normalize_start_month(cls, v: date | None) -> date | None:
        return _normalize_to_first_of_month(v)

    @model_validator(mode="after")
    def validate_rollover_fields(self) -> "CategoryCreateIn":
        if (
            self.rollover_type != RolloverType.NONE
            and self.rollover_start_month is None
        ):
            raise ValueError(
                "rollover_start_month is required when rollover is enabled"
            )
        if self.rollover_type == RolloverType.NONE:
            self.rollover_start_month = None
        return self


class CategoryUpdateIn(Schema):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=500)
    treat_as_income: Optional[bool] = None
    hidden: Optional[bool] = None
    category_group_id: Optional[int] = None
    rollover_type: Optional[RolloverType] = None
    rollover_start_month: Optional[date] = None

    @field_validator("rollover_start_month")
    @classmethod
    def normalize_start_month(cls, v: date | None) -> date | None:
        return _normalize_to_first_of_month(v)

    @model_validator(mode="after")
    def validate_rollover_fields(self) -> "CategoryUpdateIn":
        # Rollover type and start month are a coupled pair. When the
        # client touches either, they must send both so the request is
        # self-describing (no hidden dependency on persisted state).
        if self.rollover_type is None:
            return self
        if (
            self.rollover_type != RolloverType.NONE
            and self.rollover_start_month is None
        ):
            raise ValueError(
                "rollover_start_month is required when rollover_type is set "
                "to a non-none value"
            )
        if self.rollover_type == RolloverType.NONE:
            self.rollover_start_month = None
        return self
