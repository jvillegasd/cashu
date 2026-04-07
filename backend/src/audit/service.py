"""Audit logging service for recording sensitive operations."""

import logging
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession
from src.audit.models import AuditLog
from src.audit.schemas import AuditEventIn

if TYPE_CHECKING:
    from src.interfaces import IUnitOfWork

logger = logging.getLogger(__name__)


async def emit_audit_in_savepoint(session: AsyncSession, event: AuditEventIn) -> None:
    """Write an audit row directly to the session inside a SAVEPOINT."""

    try:
        async with session.begin_nested():
            audit_row = AuditLog(
                **event.model_dump(),
                performed_at=datetime.now(UTC),
            )
            session.add(audit_row)
            await session.flush()
    except Exception:
        logger.warning(
            "Failed to record audit event: %s %s",
            event.action,
            event.resource_type,
            exc_info=True,
        )


async def log_audit_event(uow: "IUnitOfWork", event: AuditEventIn) -> None:
    """Record an audit event from a UoW-aware caller inside a SAVEPOINT."""

    try:
        async with uow.session.begin_nested():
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
