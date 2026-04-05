"""Data privacy domain Pydantic schemas."""

from typing import Optional

from src.auth.schemas import UserOut, UserSettingOut
from src.category.schemas import CategoryGroupOut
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


class ExportProfile(Schema):
    """Wraps UserOut + UserSettingOut for the export profile.json."""

    user: UserOut
    settings: Optional[UserSettingOut] = None


class ExportCategories(Schema):
    """Wraps groups (with nested categories) for the export categories.json."""

    groups: list[CategoryGroupOut]
