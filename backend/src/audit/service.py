"""Audit logging service for recording sensitive operations."""

import logging
from datetime import UTC, datetime

from src.audit.schemas import AuditEventIn
from src.interfaces import IUnitOfWork

logger = logging.getLogger(__name__)


async def log_audit_event(uow: IUnitOfWork, event: AuditEventIn) -> None:
    """Record an audit event. Silently logs on failure to avoid disrupting the main flow."""
    try:
        await uow.audit_logs.create(
            **event.model_dump(),
            performed_at=datetime.now(UTC),
        )
    except Exception:
        logger.warning(
            "Failed to record audit event: %s %s",
            event.action,
            event.resource_type,
            exc_info=True,
        )
