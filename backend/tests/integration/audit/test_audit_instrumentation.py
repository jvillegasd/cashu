"""Verify that mutation endpoints write rows to audit_log."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from src.audit.constants import AuditAction
from src.audit.models import AuditLog


async def _fetch_audit_rows(session, *, action: str) -> list[AuditLog]:
    stmt = (
        select(AuditLog)
        .where(AuditLog.action == action, AuditLog.deleted_at.is_(None))
        .order_by(AuditLog.performed_at.desc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


@pytest.mark.asyncio
async def test_create_account_writes_audit_row(
    owner_client, rbac_test_data, _test_session
):
    response = await owner_client.post(
        "/accounts",
        json={
            "name": "Audited Account",
            "type": "cash",
            "balance": 0,
            "currency": "USD",
        },
    )
    assert response.status_code == 201
    created_id = response.json()["id"]

    rows = await _fetch_audit_rows(_test_session, action=AuditAction.ACCOUNT_CREATED)
    matching = [row for row in rows if row.resource_id == created_id]
    assert len(matching) == 1
    row = matching[0]
    assert row.resource_type == "account"
    assert row.user_id == rbac_test_data["owner_user_id"]
    assert row.tenant_id == rbac_test_data["tenant_id"]
    assert row.details == {"name": "Audited Account", "type": "cash", "currency": "USD"}


@pytest.mark.asyncio
async def test_delete_transaction_writes_audit_row(
    owner_client, rbac_test_data, _test_session
):
    create_response = await owner_client.post(
        "/transactions",
        json={
            "date": "2026-04-06",
            "payee": "Audit Target",
            "amount": -25,
            "currency": "USD",
            "account_id": rbac_test_data["account_id"],
            "category_id": rbac_test_data["category_id"],
        },
    )
    assert create_response.status_code == 201
    tx_id = create_response.json()["id"]

    delete_response = await owner_client.delete(f"/transactions/{tx_id}")
    assert delete_response.status_code == 204

    rows = await _fetch_audit_rows(
        _test_session, action=AuditAction.TRANSACTION_DELETED
    )
    matching = [row for row in rows if row.resource_id == tx_id]
    assert len(matching) == 1
    row = matching[0]
    assert row.resource_type == "transaction"
    assert row.user_id == rbac_test_data["owner_user_id"]
    assert row.details is not None
    assert row.details.get("payee") == "Audit Target"


@pytest.mark.asyncio
async def test_assign_permission_writes_audit_row(
    admin_client, rbac_test_data, _test_session
):
    roles_response = await admin_client.get("/admin/roles")
    assert roles_response.status_code == 200
    user_role = next(r for r in roles_response.json() if r["name"] == "user")
    user_role_assigned_ids = {p["id"] for p in user_role["permissions"]}

    perms_response = await admin_client.get("/admin/permissions")
    assert perms_response.status_code == 200
    # Pick any permission the user role does not already have (e.g. create_account)
    try:
        unassigned = next(
            p for p in perms_response.json() if p["id"] not in user_role_assigned_ids
        )
    except StopIteration:
        pytest.fail("Expected at least one permission not granted to the user role")

    assign_response = await admin_client.post(
        f"/admin/roles/{user_role['id']}/permissions/{unassigned['id']}"
    )
    assert assign_response.status_code == 201, assign_response.text

    rows = await _fetch_audit_rows(
        _test_session, action=AuditAction.PERMISSION_ASSIGNED
    )
    matching = [
        row
        for row in rows
        if row.resource_id == user_role["id"]
        and row.details is not None
        and row.details.get("permission_id") == unassigned["id"]
    ]
    assert len(matching) == 1
    row = matching[0]
    assert row.resource_type == "role_permission"
    assert row.user_id == rbac_test_data["admin_user_id"]


@pytest.mark.asyncio
async def test_audit_logging_failure_does_not_break_mutation(
    owner_client, rbac_test_data, _test_session, monkeypatch
):
    """An audit flush failure must not poison the outer transaction.

    Forces a real ``IntegrityError`` inside ``AuditLogRepository.create`` by
    monkeypatching the repo's ``create`` to add a row with an invalid
    ``user_id`` (FK violation). The actual flush inside the SAVEPOINT must
    fail, the savepoint must roll back without aborting the outer
    transaction, and the mutation must still commit and land in its table.
    """
    from sqlalchemy import select
    from sqlalchemy.exc import IntegrityError
    from src.account.models import Account
    from src.audit.repositories import AuditLogRepository

    original_create = AuditLogRepository.create

    async def _create_with_bad_fk(self, **kwargs):
        # Point at a user id that cannot exist. PostgreSQL resolves the FK at
        # flush time and raises IntegrityError inside session.flush().
        kwargs["user_id"] = 2**31 - 1
        return await original_create(self, **kwargs)

    monkeypatch.setattr(AuditLogRepository, "create", _create_with_bad_fk)

    response = await owner_client.post(
        "/accounts",
        json={
            "name": "Resilience Check",
            "type": "cash",
            "balance": 0,
            "currency": "USD",
        },
    )
    assert response.status_code == 201, response.text
    created_id = response.json()["id"]

    # Mutation must have survived: the account row exists in its own table.
    account = (
        await _test_session.execute(select(Account).where(Account.id == created_id))
    ).scalar_one()
    assert account.name == "Resilience Check"
    assert account.tenant_id == rbac_test_data["tenant_id"]

    # Audit row must NOT exist — the savepoint rolled back cleanly.
    audit_rows = await _fetch_audit_rows(
        _test_session, action=AuditAction.ACCOUNT_CREATED
    )
    assert not [row for row in audit_rows if row.resource_id == created_id]

    # Follow-up ORM work on the same session must still succeed (proves the
    # outer transaction is not in a pending-rollback state).
    follow_up = await owner_client.get(f"/accounts/{created_id}")
    assert follow_up.status_code == 200

    # Sanity: patched create actually raises when called outside a savepoint.
    with pytest.raises(IntegrityError):
        async with _test_session.begin_nested():
            await AuditLogRepository(_test_session).create(
                action=AuditAction.ACCOUNT_CREATED,
                resource_type="account",
                user_id=2**31 - 1,
                tenant_id=rbac_test_data["tenant_id"],
                performed_at=datetime.now(UTC),
            )
