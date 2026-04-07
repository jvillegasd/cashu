"""Tests for the GET /admin/audit viewer endpoint."""

from datetime import UTC, datetime

import pytest
from src.audit.constants import AuditAction, AuditResource
from src.audit.models import AuditLog


@pytest.fixture
async def seeded_audit_rows(_test_session, rbac_test_data):
    """Seed three audit rows the viewer should return."""
    rows = [
        AuditLog(
            user_id=rbac_test_data["admin_user_id"],
            tenant_id=rbac_test_data["tenant_id"],
            action=AuditAction.ACCOUNT_CREATED,
            resource_type=AuditResource.ACCOUNT,
            resource_id=rbac_test_data["account_id"],
            ip_address="203.0.113.1",
            user_agent="pytest",
            details={"name": "Seeded A"},
            performed_at=datetime.now(UTC),
        ),
        AuditLog(
            user_id=rbac_test_data["owner_user_id"],
            tenant_id=rbac_test_data["tenant_id"],
            action=AuditAction.TRANSACTION_CREATED,
            resource_type=AuditResource.TRANSACTION,
            resource_id=1234,
            ip_address="203.0.113.2",
            user_agent="pytest",
            details={"payee": "Seeded T"},
            performed_at=datetime.now(UTC),
        ),
        AuditLog(
            user_id=rbac_test_data["owner_user_id"],
            tenant_id=rbac_test_data["tenant_id"],
            action=AuditAction.ACCOUNT_DELETED,
            resource_type=AuditResource.ACCOUNT,
            resource_id=rbac_test_data["account_id"],
            ip_address="203.0.113.3",
            user_agent="pytest",
            details={"mode": "delete"},
            performed_at=datetime.now(UTC),
        ),
    ]
    _test_session.add_all(rows)
    await _test_session.flush()
    return rows


@pytest.mark.asyncio
async def test_admin_can_list_audit_events(admin_client, seeded_audit_rows):
    response = await admin_client.get("/admin/audit?page=1&page_size=50")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] >= 3
    actions = {item["action"] for item in body["items"]}
    assert {
        AuditAction.ACCOUNT_CREATED,
        AuditAction.TRANSACTION_CREATED,
        AuditAction.ACCOUNT_DELETED,
    }.issubset(actions)


@pytest.mark.asyncio
async def test_audit_events_include_actor_metadata(admin_client, seeded_audit_rows):
    response = await admin_client.get(
        f"/admin/audit?action={AuditAction.ACCOUNT_CREATED}"
    )
    assert response.status_code == 200
    items = response.json()["items"]
    assert items
    first = items[0]
    assert first["action"] == AuditAction.ACCOUNT_CREATED
    assert first["user_email"] is not None
    assert first["tenant_name"] is not None
    assert first["ip_address"] == "203.0.113.1"
    assert first["details"] == {"name": "Seeded A"}


@pytest.mark.asyncio
async def test_audit_events_filter_by_action(admin_client, seeded_audit_rows):
    response = await admin_client.get(
        f"/admin/audit?action={AuditAction.TRANSACTION_CREATED}"
    )
    assert response.status_code == 200
    items = response.json()["items"]
    assert all(item["action"] == AuditAction.TRANSACTION_CREATED for item in items)


@pytest.mark.asyncio
async def test_owner_cannot_view_audit_events(owner_client, seeded_audit_rows):
    response = await owner_client.get("/admin/audit")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_regular_user_cannot_view_audit_events(
    regular_user_client, seeded_audit_rows
):
    response = await regular_user_client.get("/admin/audit")
    assert response.status_code == 403
