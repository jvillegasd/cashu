"""Audit logging service for recording sensitive operations."""

import logging
from datetime import UTC, datetime
from typing import Any, Optional

from src.interfaces import IUnitOfWork

logger = logging.getLogger(__name__)


async def log_audit_event(
    uow: IUnitOfWork,
    action: str,
    resource_type: str,
    user_id: Optional[int] = None,
    tenant_id: Optional[int] = None,
    resource_id: Optional[int] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    details: Optional[dict[str, Any]] = None,
) -> None:
    """Record an audit event. Silently logs on failure to avoid disrupting the main flow."""
    try:
        await uow.audit_logs.create(
            user_id=user_id,
            tenant_id=tenant_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=details,
            performed_at=datetime.now(UTC),
        )
    except Exception:
        logger.warning(
            "Failed to record audit event: %s %s", action, resource_type, exc_info=True
        )
