"""Category domain Pydantic schemas."""

from datetime import date
from typing import Optional

from pydantic import Field
from src.category.constants import RolloverType
from src.schemas import Schema, UTCDatetime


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


class CategoryUpdateIn(Schema):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=500)
    treat_as_income: Optional[bool] = None
    hidden: Optional[bool] = None
    category_group_id: Optional[int] = None
    rollover_type: Optional[RolloverType] = None
    rollover_start_month: Optional[date] = None
