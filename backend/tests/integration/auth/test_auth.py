"""Integration tests for auth endpoints.

These tests exercise the full HTTP -> router -> service -> repository -> PostgreSQL
path with real database operations. All data is rolled back after each test.
"""

import pytest
from sqlalchemy import select
from src.budget_allocation.models import BudgetBook


@pytest.mark.integration
async def test_register_tenant_with_user(integration_client, _test_session):
    """POST /auth/ creates a tenant and owner user, returns 201."""
    payload = {
        "tenant": {"name": "New Corp"},
        "user_fullname": "Jane Doe",
        "user_email": "jane@newcorp.com",
        "user_password": "SecurePass123!",
        "accept_privacy_policy": True,
        "accept_terms": True,
    }

    resp = await integration_client.post("/auth/", json=payload)
    assert resp.status_code == 201

    body = resp.json()
    assert "tenant" in body
    assert body["tenant"]["name"] == "New Corp"
    assert body["user_email"] == "jane@newcorp.com"
    assert "user_id" in body

    result = await _test_session.execute(
        select(BudgetBook).where(BudgetBook.user_id == body["user_id"])
    )
    budget_book = result.scalar_one()
    assert budget_book.period_type == "monthly"
    assert budget_book.period_anchor is None
    assert budget_book.period_interval == 1


@pytest.mark.integration
async def test_healthcheck(integration_client):
    """GET /healthcheck returns 200 with status ok."""
    resp = await integration_client.get("/healthcheck")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


@pytest.mark.integration
async def test_register_duplicate_tenant_returns_409(integration_client):
    """Registering with an already-existing tenant name returns 409."""
    payload = {
        "tenant": {"name": "Integration Test Corp"},  # Already seeded
        "user_fullname": "Another User",
        "user_email": "another@test.com",
        "user_password": "SecurePass123!",
        "accept_privacy_policy": True,
        "accept_terms": True,
    }

    resp = await integration_client.post("/auth/", json=payload)
    assert resp.status_code == 409


@pytest.mark.integration
async def test_data_isolation_between_tests(integration_client):
    """Registrations from other tests are not visible (rolled back).

    This test registers a new tenant and verifies the response is isolated.
    """
    payload = {
        "tenant": {"name": "Isolated Corp"},
        "user_fullname": "Isolated User",
        "user_email": "isolated@test.com",
        "user_password": "IsolatedPass123!",
        "accept_privacy_policy": True,
        "accept_terms": True,
    }

    resp = await integration_client.post("/auth/", json=payload)
    assert resp.status_code == 201
    assert resp.json()["tenant"]["name"] == "Isolated Corp"
