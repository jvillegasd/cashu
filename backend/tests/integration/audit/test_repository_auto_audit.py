"""Verify that ``BaseRepository`` writes audit rows automatically."""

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
    assert len(matching) == 1

    row = matching[0]
    assert row.user_id == rbac_test_data["owner_user_id"]
    assert row.tenant_id == rbac_test_data["tenant_id"]
    assert row.ip_address == "127.0.0.1"

    details: dict[str, Any] = row.details or {}
    assert "after" in details
    assert details["after"]["name"] == "Auto-Audit Cash"
    assert details["after"]["currency"] == "USD"
    assert "before" not in details
    assert "name" in details["changed"]
    assert "currency" in details["changed"]


@pytest.mark.asyncio
async def test_update_emits_generic_audit_row_with_diff(rbac_test_data, _test_session):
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
    assert "name" in details["changed"]


@pytest.mark.asyncio
async def test_no_op_update_does_not_emit_audit_row(rbac_test_data, _test_session):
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
    assert "after" not in details


@pytest.mark.asyncio
async def test_no_audit_context_skips_auto_emit(rbac_test_data, _test_session):
    repo = AccountRepository(_test_session, rbac_test_data["tenant_id"])

    account = await repo.create(name="Silent", type="cash", balance=0, currency="USD")

    rows = await _fetch_auto_audit_rows(
        _test_session, action=AuditAction.CREATE, resource_type="account"
    )
    assert not [row for row in rows if row.resource_id == account.id]


@pytest.mark.asyncio
async def test_bulk_update_records_actual_changed_columns(
    rbac_test_data, _test_session
):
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
        row.resource_id: row for row in rows if row.resource_id in {first.id, second.id}
    }
    assert set(by_id.keys()) == {first.id, second.id}

    first_details = by_id[first.id].details or {}
    second_details = by_id[second.id].details or {}

    assert "balance" in first_details["changed"]
    assert "name" in first_details["changed"]
    assert "changed" not in first_details["changed"]
    assert "name" in second_details["changed"]
    assert "changed" not in second_details["changed"]
    assert "before" not in first_details
    assert "after" not in first_details


@pytest.mark.asyncio
async def test_bulk_hard_delete_emits_audit_with_before_snapshots(
    rbac_test_data, _test_session
):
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
        assert "after" not in details

    assert keep.id not in by_id


@pytest.mark.asyncio
async def test_notification_repository_skips_audit(rbac_test_data, _test_session):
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
        title="Should not appear in audit",
        icon="bell",
        icon_color="blue",
    )
    await repo.hard_delete_by_id(notification.id)

    create_rows = await _fetch_auto_audit_rows(
        _test_session, action=AuditAction.CREATE, resource_type="notification"
    )
    delete_rows = await _fetch_auto_audit_rows(
        _test_session, action=AuditAction.DELETE, resource_type="notification"
    )
    assert not [row for row in create_rows if row.resource_id == notification.id]
    assert not [row for row in delete_rows if row.resource_id == notification.id]


@pytest.mark.asyncio
async def test_audit_log_repository_skips_self(rbac_test_data, _test_session):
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

    rows = await _fetch_auto_audit_rows(
        _test_session, action=AuditAction.CREATE, resource_type="audit_log"
    )
    assert not [row for row in rows if row.resource_id == audit_row.id]
