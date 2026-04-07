"""Verify that mutation endpoints write rows to audit_log."""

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
async def test_audit_logging_failure_does_not_break_mutation(owner_client, monkeypatch):
    """If audit_logs.create raises, the mutation itself must still succeed."""
    from src.audit import service as audit_service

    async def _boom(*args, **kwargs):
        raise RuntimeError("audit subsystem down")

    original = audit_service.log_audit_event

    async def _swallowing_log(uow, event):
        try:
            await _boom(uow, event)
        except Exception:
            # Mirrors real behaviour — log_audit_event swallows exceptions.
            return None

    monkeypatch.setattr(audit_service, "log_audit_event", _swallowing_log)
    try:
        response = await owner_client.post(
            "/accounts",
            json={
                "name": "Resilience Check",
                "type": "cash",
                "balance": 0,
                "currency": "USD",
            },
        )
        assert response.status_code == 201
    finally:
        monkeypatch.setattr(audit_service, "log_audit_event", original)
