"""Data privacy domain Pydantic schemas."""

from typing import Optional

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
