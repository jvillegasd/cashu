"""Audit logging service for recording sensitive operations."""

import logging
from datetime import UTC, datetime

from src.audit.schemas import AuditEventIn
from src.interfaces import IUnitOfWork

logger = logging.getLogger(__name__)


async def log_audit_event(uow: IUnitOfWork, event: AuditEventIn) -> None:
    """Record an audit event inside a SAVEPOINT so a flush failure cannot
    poison the outer transaction.

    ``uow.audit_logs.create()`` ends in ``session.flush()``. If that flush
    fails — e.g. because of an integrity violation, a schema drift, or a
    connection drop — SQLAlchemy marks the outer transaction as pending
    rollback and every subsequent operation on the session raises
    ``PendingRollbackError`` until it is explicitly rolled back. Without
    isolation that means a single audit failure would destroy the caller's
    mutation at commit time, which is strictly worse than letting the audit
    exception bubble up.

    Wrapping the write in ``session.begin_nested()`` gives us a SAVEPOINT:
    the savepoint rolls back on any exception that leaks out of the nested
    block, the outer transaction stays alive, and the mutation commits
    normally. We still swallow the exception so the original request path
    is never affected by an audit subsystem hiccup.
    """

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
