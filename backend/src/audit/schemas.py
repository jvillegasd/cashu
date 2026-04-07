"""Audit logging domain Pydantic schemas."""

from datetime import datetime
from typing import Any, Optional

from pydantic import ConfigDict
from src.schemas import Schema, UTCDatetime


class AuditEventIn(Schema):
    action: str
    resource_type: str
    user_id: Optional[int] = None
    tenant_id: Optional[int] = None
    resource_id: Optional[int] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    details: Optional[dict[str, Any]] = None


class AuditLogOut(Schema):
    """Enriched audit-log row for admin consumption."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: Optional[int] = None
    user_email: Optional[str] = None
    user_fullname: Optional[str] = None
    tenant_id: Optional[int] = None
    tenant_name: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[int] = None
    ip_address: Optional[str] = None
    details: Optional[dict[str, Any]] = None
    performed_at: UTCDatetime


class AuditLogRow(Schema):
    """Internal repository row result for audit-log queries."""

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    id: int
    user_id: Optional[int]
    user_email: Optional[str]
    user_fullname: Optional[str]
    tenant_id: Optional[int]
    tenant_name: Optional[str]
    action: str
    resource_type: str
    resource_id: Optional[int]
    ip_address: Optional[str]
    details: Optional[dict[str, Any]]
    performed_at: datetime
