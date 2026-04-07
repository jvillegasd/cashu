"""Verify that ``BaseRepository`` writes audit rows automatically.

These tests exercise the repository directly, not the HTTP layer, so they
prove the auto-audit hook fires regardless of which router happens to call
into the repository. The router-side ``log_audit_event`` calls are tested
elsewhere in ``test_audit_instrumentation.py``.
"""

from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy import select
from src.account.repositories import AccountRepository
from src.audit.constants import AuditAction
from src.audit.context import AuditContext
from src.audit.models import AuditLog
from src.audit.repositories import AuditLogRepository

pytestmark = pytest.mark.integration


def _make_context(*, user_id: int, tenant_id: int) -> AuditContext:
    """Build an in-test ``AuditContext`` without going through FastAPI."""

    return AuditContext(
        user_id=user_id,
        tenant_id=tenant_id,
        ip_address="127.0.0.1",
        user_agent="pytest/auto-audit",
    )


async def _fetch_auto_audit_rows(
    session, *, action: str, resource_type: str
) -> list[AuditLog]:
    stmt = (
        select(AuditLog)
        .where(
            AuditLog.action == action,
            AuditLog.resource_type == resource_type,
            AuditLog.deleted_at.is_(None),
        )
        .order_by(AuditLog.performed_at.desc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


@pytest.mark.asyncio
async def test_create_emits_generic_audit_row_with_after_snapshot(
    rbac_test_data, _test_session
):
    """``repo.create`` writes a CREATE row with the full column snapshot."""

    repo = AccountRepository(
        _test_session,
        rbac_test_data["tenant_id"],
        audit_context=_make_context(
            user_id=rbac_test_data["owner_user_id"],
            tenant_id=rbac_test_data["tenant_id"],
        ),
    )

    account = await repo.create(
        name="Auto-Audit Cash",
        type="cash",
        balance=0,
        currency="USD",
    )

    rows = await _fetch_auto_audit_rows(
        _test_session, action=AuditAction.CREATE, resource_type="account"
    )
    matching = [row for row in rows if row.resource_id == account.id]
    assert len(matching) == 1, "expected exactly one auto-audit row for the create"

    row = matching[0]
    assert row.user_id == rbac_test_data["owner_user_id"]
    assert row.tenant_id == rbac_test_data["tenant_id"]
    assert row.ip_address == "127.0.0.1"

    details: dict[str, Any] = row.details or {}
    assert "after" in details
    assert details["after"]["name"] == "Auto-Audit Cash"
    assert details["after"]["currency"] == "USD"
    # No "before" on a create.
    assert "before" not in details
    # ``changed`` should list every column that landed in the snapshot.
    assert "name" in details["changed"]
    assert "currency" in details["changed"]


@pytest.mark.asyncio
async def test_update_emits_generic_audit_row_with_diff(rbac_test_data, _test_session):
    """``repo.update_by_id`` records both before and after snapshots."""

    repo = AccountRepository(
        _test_session,
        rbac_test_data["tenant_id"],
        audit_context=_make_context(
            user_id=rbac_test_data["owner_user_id"],
            tenant_id=rbac_test_data["tenant_id"],
        ),
    )

    account = await repo.create(
        name="Original Name",
        type="cash",
        balance=0,
        currency="USD",
    )

    await repo.update_by_id(account.id, name="Renamed")

    rows = await _fetch_auto_audit_rows(
        _test_session, action=AuditAction.UPDATE, resource_type="account"
    )
    matching = [row for row in rows if row.resource_id == account.id]
    assert len(matching) == 1

    details = matching[0].details or {}
    assert details["before"]["name"] == "Original Name"
    assert details["after"]["name"] == "Renamed"
    # ``name`` must be in the diff. ``updated_at`` is also in the diff
    # because SQLAlchemy's ``onupdate=func.now()`` re-stamps it on every
    # write — that's a faithful record of the row state and not a bug.
    assert "name" in details["changed"]


@pytest.mark.asyncio
async def test_no_op_update_does_not_emit_audit_row(rbac_test_data, _test_session):
    """An update that changes nothing must not produce an audit row.

    Otherwise the trail fills up with low-signal rows from idempotent PUT
    requests.
    """

    repo = AccountRepository(
        _test_session,
        rbac_test_data["tenant_id"],
        audit_context=_make_context(
            user_id=rbac_test_data["owner_user_id"],
            tenant_id=rbac_test_data["tenant_id"],
        ),
    )
    account = await repo.create(name="Stable", type="cash", balance=0, currency="USD")

    await repo.update_by_id(account.id, name="Stable")

    rows = await _fetch_auto_audit_rows(
        _test_session, action=AuditAction.UPDATE, resource_type="account"
    )
    assert not [row for row in rows if row.resource_id == account.id]


@pytest.mark.asyncio
async def test_soft_delete_emits_generic_audit_row_with_before_snapshot(
    rbac_test_data, _test_session
):
    """``repo.delete_by_id`` records the pre-deletion column snapshot."""

    repo = AccountRepository(
        _test_session,
        rbac_test_data["tenant_id"],
        audit_context=_make_context(
            user_id=rbac_test_data["owner_user_id"],
            tenant_id=rbac_test_data["tenant_id"],
        ),
    )
    account = await repo.create(name="Doomed", type="cash", balance=0, currency="USD")

    await repo.delete_by_id(account.id)

    rows = await _fetch_auto_audit_rows(
        _test_session, action=AuditAction.DELETE, resource_type="account"
    )
    matching = [row for row in rows if row.resource_id == account.id]
    assert len(matching) == 1

    details = matching[0].details or {}
    assert details["before"]["name"] == "Doomed"
    # Soft delete leaves the row in the table; the snapshot should still
    # capture it before the deleted_at column is set, and the after-snapshot
    # is intentionally absent (we did not refresh post-write).
    assert "after" not in details


@pytest.mark.asyncio
async def test_no_audit_context_skips_auto_emit(rbac_test_data, _test_session):
    """A repository built without an audit context must not write rows.

    This is the safety net for background tasks and tests that bypass the
    UoW factory. The repo still works; it just stays silent.
    """

    repo = AccountRepository(_test_session, rbac_test_data["tenant_id"])
    # Deliberately leave ``_audit_context`` at its default (None).

    account = await repo.create(name="Silent", type="cash", balance=0, currency="USD")

    rows = await _fetch_auto_audit_rows(
        _test_session, action=AuditAction.CREATE, resource_type="account"
    )
    assert not [row for row in rows if row.resource_id == account.id]


@pytest.mark.asyncio
async def test_audit_log_repository_skips_self(rbac_test_data, _test_session):
    """The audit-log table itself must never produce auto-audit rows.

    Otherwise every audit write would trigger another audit write of the
    audit write, which would either recurse forever or pollute the trail.
    """

    repo = AuditLogRepository(
        _test_session,
        audit_context=_make_context(
            user_id=rbac_test_data["owner_user_id"],
            tenant_id=rbac_test_data["tenant_id"],
        ),
    )

    audit_row = await repo.create(
        action=AuditAction.LOGIN,
        resource_type="auth",
        user_id=rbac_test_data["owner_user_id"],
        tenant_id=rbac_test_data["tenant_id"],
        performed_at=datetime.now(UTC),
    )

    # The original row exists, but no extra "create" row was emitted for it.
    rows = await _fetch_auto_audit_rows(
        _test_session, action=AuditAction.CREATE, resource_type="audit_log"
    )
    assert not [row for row in rows if row.resource_id == audit_row.id]
