"""RBAC enforcement tests for admin endpoints.

Verifies that only the admin role can access /admin/* endpoints. Both the
tenant_owner and the regular user roles must receive 403.
"""

import pytest


@pytest.mark.asyncio
async def test_admin_role_can_view_metrics(admin_client):
    response = await admin_client.get("/admin/metrics")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_owner_role_cannot_view_metrics(owner_client):
    response = await owner_client.get("/admin/metrics")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_user_role_cannot_view_metrics(regular_user_client):
    response = await regular_user_client.get("/admin/metrics")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_role_can_list_users(admin_client):
    response = await admin_client.get("/admin/users")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_owner_role_cannot_list_users(owner_client):
    response = await owner_client.get("/admin/users")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_user_role_cannot_list_users(regular_user_client):
    response = await regular_user_client.get("/admin/users")
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_role_can_list_roles(admin_client):
    response = await admin_client.get("/admin/roles")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_owner_role_cannot_list_roles(owner_client):
    response = await owner_client.get("/admin/roles")
    assert response.status_code == 403
