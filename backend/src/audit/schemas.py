"""Audit logging domain Pydantic schemas."""

from typing import Any, Optional

from src.schemas import Schema


class AuditEventIn(Schema):
    action: str
    resource_type: str
    user_id: Optional[int] = None
    tenant_id: Optional[int] = None
    resource_id: Optional[int] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    details: Optional[dict[str, Any]] = None
