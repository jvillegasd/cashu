"""RBAC enforcement tests for business endpoints.

Verifies that the read-only `user` role can read but not write, while the
`tenant_owner` role has full CRUD access. Each test exercises a representative
endpoint from a different module.
"""

import pytest


# ─── Account ───


@pytest.mark.asyncio
async def test_user_role_can_read_accounts(regular_user_client):
    response = await regular_user_client.get("/accounts")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_user_role_cannot_create_account(regular_user_client):
    response = await regular_user_client.post(
        "/accounts",
        json={
            "name": "Forbidden",
            "type": "cash",
            "balance": 0,
            "currency": "USD",
        },
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_user_role_cannot_update_account(regular_user_client, account_id):
    response = await regular_user_client.put(
        f"/accounts/{account_id}",
        json={"name": "Renamed"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_user_role_cannot_close_account(regular_user_client, account_id):
    response = await regular_user_client.post(
        f"/accounts/{account_id}/close",
        json={"closed_at": "2026-04-06"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_owner_role_can_create_account(owner_client):
    response = await owner_client.post(
        "/accounts",
        json={
            "name": "Allowed",
            "type": "cash",
            "balance": 0,
            "currency": "USD",
        },
    )
    assert response.status_code == 201


# ─── Category ───


@pytest.mark.asyncio
async def test_user_role_can_read_categories(regular_user_client):
    response = await regular_user_client.get("/categories")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_user_role_cannot_create_category(regular_user_client):
    response = await regular_user_client.post(
        "/categories",
        json={"name": "New", "treat_as_income": False, "hidden": False},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_owner_role_can_create_category(owner_client):
    response = await owner_client.post(
        "/categories",
        json={"name": "Owner Cat", "treat_as_income": False, "hidden": False},
    )
    assert response.status_code == 201


# ─── Transaction ───


@pytest.mark.asyncio
async def test_user_role_can_read_transactions(regular_user_client):
    response = await regular_user_client.get("/transactions")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_user_role_can_export_transactions(regular_user_client):
    response = await regular_user_client.get("/transactions/export")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_user_role_cannot_create_transaction(
    regular_user_client, account_id, category_id
):
    response = await regular_user_client.post(
        "/transactions",
        json={
            "date": "2026-04-06",
            "payee": "Forbidden",
            "amount": -10,
            "currency": "USD",
            "account_id": account_id,
            "category_id": category_id,
        },
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_user_role_cannot_import_transactions(regular_user_client, account_id):
    files = {"file": ("test.csv", b"date,amount\n2026-04-06,10\n", "text/csv")}
    data = {"account_id": str(account_id)}
    response = await regular_user_client.post(
        "/transactions/import", files=files, data=data
    )
    assert response.status_code == 403


# ─── Budget ───


@pytest.mark.asyncio
async def test_user_role_can_read_budgets(regular_user_client):
    response = await regular_user_client.get("/budgets")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_user_role_cannot_create_budget(regular_user_client, category_id):
    response = await regular_user_client.post(
        "/budgets",
        json={"month": "2026-04-01", "budgeted": 500, "category_id": category_id},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_user_role_cannot_clear_budgets(regular_user_client):
    response = await regular_user_client.delete("/budgets/clear?month=2026-04-01")
    assert response.status_code == 403


# ─── Recurrent ───


@pytest.mark.asyncio
async def test_user_role_can_read_recurrent(regular_user_client):
    response = await regular_user_client.get("/recurrent-transactions")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_user_role_cannot_create_recurrent(
    regular_user_client, account_id, category_id
):
    response = await regular_user_client.post(
        "/recurrent-transactions",
        json={
            "merchant": "Forbidden",
            "cadence": "monthly",
            "anchor_date": "2026-04-06",
            "expected_amount": -10,
            "currency": "USD",
            "status": "active",
            "start_date": "2026-04-01",
            "category_id": category_id,
            "account_id": account_id,
        },
    )
    assert response.status_code == 403


# ─── Dashboard ───


@pytest.mark.asyncio
async def test_user_role_can_read_dashboard_summary(regular_user_client):
    response = await regular_user_client.get("/dashboard/summary")
    assert response.status_code == 200


# ─── Notifications ───


@pytest.mark.asyncio
async def test_user_role_can_manage_notifications(regular_user_client):
    response = await regular_user_client.get("/notifications")
    assert response.status_code == 200
