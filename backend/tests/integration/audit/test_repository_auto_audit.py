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
async def test_bulk_update_records_actual_changed_columns(
    rbac_test_data, _test_session
):
    """``bulk_update`` audit rows must list the real column names changed.

    Regression for the bug where ``_emit_audit`` re-derived ``changed``
    from the top-level keys of the wrapper dict and stored ``["changed"]``
    instead of e.g. ``["balance", "name"]``. The fix routes bulk_update
    through the explicit-details mode of ``_emit_audit``.
    """

    repo = AccountRepository(
        _test_session,
        rbac_test_data["tenant_id"],
        audit_context=_make_context(
            user_id=rbac_test_data["owner_user_id"],
            tenant_id=rbac_test_data["tenant_id"],
        ),
    )
    first = await repo.create(name="A", type="cash", balance=0, currency="USD")
    second = await repo.create(name="B", type="cash", balance=0, currency="USD")

    await repo.bulk_update(
        [
            {"id": first.id, "name": "A-renamed", "balance": 100},
            {"id": second.id, "name": "B-renamed"},
        ]
    )

    rows = await _fetch_auto_audit_rows(
        _test_session, action=AuditAction.UPDATE, resource_type="account"
    )
    by_id = {
        row.resource_id: row
        for row in rows
        if row.resource_id in {first.id, second.id}
    }
    assert set(by_id.keys()) == {first.id, second.id}

    first_details = by_id[first.id].details or {}
    second_details = by_id[second.id].details or {}

    # The bug stored ``["changed"]`` here. The fix must store the actual
    # column names that bulk_update wrote. ``TenantableRepository.bulk_update``
    # also injects ``tenant_id`` into every value dict for safety, so it
    # legitimately shows up alongside the caller's columns.
    assert "balance" in first_details["changed"]
    assert "name" in first_details["changed"]
    assert "changed" not in first_details["changed"]  # the regression marker
    assert "name" in second_details["changed"]
    assert "changed" not in second_details["changed"]
    # Bulk update has no instance state to snapshot, so before/after must
    # be absent — neither path should silently fall back to the diff mode.
    assert "before" not in first_details
    assert "after" not in first_details


@pytest.mark.asyncio
async def test_bulk_hard_delete_emits_audit_with_before_snapshots(
    rbac_test_data, _test_session
):
    """``bulk_hard_delete`` must capture full ``before`` snapshots.

    Regression: the v1 implementation only used ``RETURNING id`` and
    emitted audit rows with no ``before``, undercutting the PR's promise
    that repository CRUD records full row state. The fix loads the rows
    with a preceding SELECT and snapshots each one before the DELETE.
    """

    repo = AccountRepository(
        _test_session,
        rbac_test_data["tenant_id"],
        audit_context=_make_context(
            user_id=rbac_test_data["owner_user_id"],
            tenant_id=rbac_test_data["tenant_id"],
        ),
    )
    keep = await repo.create(name="Keeper", type="cash", balance=0, currency="USD")
    doomed_1 = await repo.create(
        name="Doomed-1", type="cash", balance=0, currency="USD"
    )
    doomed_2 = await repo.create(
        name="Doomed-2", type="cash", balance=0, currency="USD"
    )

    from src.constants import BRACKET_OPERATORS
    from src.schemas import QueryFilter

    deleted = await repo.bulk_hard_delete(
        [
            QueryFilter(
                field_name="name",
                operation=BRACKET_OPERATORS["[in]"],
                value=[doomed_1.name, doomed_2.name],
            )
        ]
    )
    assert deleted == 2

    rows = await _fetch_auto_audit_rows(
        _test_session, action=AuditAction.DELETE, resource_type="account"
    )
    by_id = {
        row.resource_id: row
        for row in rows
        if row.resource_id in {doomed_1.id, doomed_2.id}
    }
    assert set(by_id.keys()) == {doomed_1.id, doomed_2.id}

    for resource_id, expected_name in (
        (doomed_1.id, "Doomed-1"),
        (doomed_2.id, "Doomed-2"),
    ):
        details = by_id[resource_id].details or {}
        assert details["before"]["name"] == expected_name
        # bulk_hard_delete is a delete, so no after snapshot.
        assert "after" not in details

    # The keeper must not appear in the delete trail.
    assert keep.id not in by_id


@pytest.mark.asyncio
async def test_notification_hard_delete_emits_audit_through_base(
    rbac_test_data, _test_session
):
    """``NotificationRepository.hard_delete_by_id`` must fire auto-audit.

    The original override used a raw ``DELETE`` statement that bypassed
    ``BaseRepository.hard_delete_by_id`` entirely, so notification deletes
    were silent. The fix routes the delete back through the base method
    after a user-scoped lookup.
    """

    from src.notification.repositories import NotificationRepository

    repo = NotificationRepository(
        _test_session,
        rbac_test_data["tenant_id"],
        rbac_test_data["owner_user_id"],
        audit_context=_make_context(
            user_id=rbac_test_data["owner_user_id"],
            tenant_id=rbac_test_data["tenant_id"],
        ),
    )
    notification = await repo.create(
        category="account",
        type="account_created",
        title="Test notification",
        message="body",
        icon="bell",
        icon_color="blue",
    )

    await repo.hard_delete_by_id(notification.id)

    rows = await _fetch_auto_audit_rows(
        _test_session, action=AuditAction.DELETE, resource_type="notification"
    )
    matching = [row for row in rows if row.resource_id == notification.id]
    assert len(matching) == 1
    details = matching[0].details or {}
    assert details["before"]["title"] == "Test notification"


@pytest.mark.asyncio
async def test_notification_hard_delete_all_emits_audit_per_row(
    rbac_test_data, _test_session
):
    """``NotificationRepository.hard_delete_all`` must emit one row per delete.

    Same regression as ``hard_delete_by_id``: the override used a raw
    bulk DELETE that bypassed the base class. The fix routes through
    ``bulk_hard_delete``, which (after the v1.1 fix) loads rows first
    and emits a per-row audit entry with a full ``before`` snapshot.
    """

    from src.notification.repositories import NotificationRepository

    repo = NotificationRepository(
        _test_session,
        rbac_test_data["tenant_id"],
        rbac_test_data["owner_user_id"],
        audit_context=_make_context(
            user_id=rbac_test_data["owner_user_id"],
            tenant_id=rbac_test_data["tenant_id"],
        ),
    )
    first = await repo.create(
        category="account",
        type="account_created",
        title="First",
        icon="bell",
        icon_color="blue",
    )
    second = await repo.create(
        category="account",
        type="account_updated",
        title="Second",
        icon="bell",
        icon_color="blue",
    )

    deleted = await repo.hard_delete_all()
    assert deleted == 2

    rows = await _fetch_auto_audit_rows(
        _test_session, action=AuditAction.DELETE, resource_type="notification"
    )
    by_id = {
        row.resource_id: row
        for row in rows
        if row.resource_id in {first.id, second.id}
    }
    assert set(by_id.keys()) == {first.id, second.id}
    assert (by_id[first.id].details or {})["before"]["title"] == "First"
    assert (by_id[second.id].details or {})["before"]["title"] == "Second"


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
