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


async def emit_audit_in_savepoint(
    session: AsyncSession, event: AuditEventIn
) -> None:
    """Write an audit row using only the session, isolated by a SAVEPOINT.

    Low-level entry point used by the ``BaseRepository`` auto-audit hook,
    which has a session but no ``UnitOfWork`` handle. The audit row is added
    directly to the session (bypassing ``AuditLogRepository``) because the
    repository's own ``create`` would re-enter ``BaseRepository.create`` and,
    while the ``__audit_skip__`` flag would prevent infinite recursion, the
    extra method dispatch buys us nothing here. Exceptions inside the nested
    block roll back only the SAVEPOINT and are swallowed: an audit hiccup
    must never poison the caller's mutation.
    """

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
    """Record an audit event from a UoW-aware caller (routers, services).

    Goes through ``uow.audit_logs.create`` so test doubles that patch the
    repository continue to control writes from explicit semantic call sites
    (login, password change, budget copy, ...). The
    :func:`emit_audit_in_savepoint` path is reserved for the
    ``BaseRepository`` auto-audit hook, which already operates one layer
    below the repository.

    The SAVEPOINT pattern stays here for the same reason it always has: a
    flush failure during the audit write would otherwise mark the outer
    transaction as pending rollback and break the caller's mutation at
    commit time.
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
