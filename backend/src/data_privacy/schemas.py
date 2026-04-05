"""Data privacy domain Pydantic schemas."""

from datetime import date
from typing import Optional

from pydantic import ConfigDict

from src.schemas import Schema, UTCDatetime


class DataErasureConfirmIn(Schema):
    password: str


class ConsentOut(Schema):
    privacy_policy_accepted_at: Optional[UTCDatetime] = None
    terms_accepted_at: Optional[UTCDatetime] = None
    privacy_policy_version: Optional[str] = None


class ConsentUpdateIn(Schema):
    accept_privacy_policy: bool = False
    accept_terms: bool = False
    privacy_policy_version: Optional[str] = None


# ---------------------------------------------------------------------------
# Data export schemas (GDPR Art. 20)
# ---------------------------------------------------------------------------


class ExportUserSettings(Schema):
    language: str
    budget_name: str
    primary_currency: str
    supported_currencies: list[str]
    theme: str
    base_income: str


class ExportProfile(Schema):
    fullname: str
    email: str
    tenant_id: int
    created_at: UTCDatetime
    settings: Optional[ExportUserSettings] = None


class ExportAccount(Schema):
    model_config = ConfigDict(from_attributes=True)

    name: str
    type: str
    balance: float
    currency: str
    status: str
    created_at: UTCDatetime


class ExportCategory(Schema):
    name: str
    group: Optional[str] = None
    treat_as_income: bool
    hidden: bool


class ExportCategoryGroup(Schema):
    model_config = ConfigDict(from_attributes=True)

    name: str
    treat_as_income: bool
    hidden: bool


class ExportCategories(Schema):
    groups: list[ExportCategoryGroup]
    categories: list[ExportCategory]


class ExportBudget(Schema):
    month: date
    budgeted: float
    category: Optional[str] = None


class ExportRecurrent(Schema):
    merchant: str
    cadence: str
    expected_amount: float
    currency: str
    status: str
    start_date: date
    end_date: Optional[date] = None
    category: Optional[str] = None
    account: Optional[str] = None


class ExportNotification(Schema):
    title: str
    message: str
    category: str
    type: str
    is_read: bool
    created_at: UTCDatetime
