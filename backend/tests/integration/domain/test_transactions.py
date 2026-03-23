"""Integration tests for transaction CRUD endpoints."""

import pytest


@pytest.mark.integration
async def test_create_transaction(integration_client, account_id, category_id):
    """POST /transactions creates a transaction and returns 201."""
    resp = await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-15",
            "payee": "Landlord",
            "amount": -1500.00,
            "account_id": account_id,
            "category_id": category_id,
            "is_income": False,
            "notes": "March rent",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["payee"] == "Landlord"
    assert body["amount"] == -1500.00
    assert body["account_id"] == account_id
    assert body["category_id"] == category_id
    assert body["is_income"] is False


@pytest.mark.integration
async def test_create_income_transaction(integration_client, account_id):
    """POST /transactions with is_income=true creates an income entry."""
    resp = await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-01",
            "payee": "ACME Corp",
            "amount": 5000.00,
            "account_id": account_id,
            "is_income": True,
        },
    )
    assert resp.status_code == 201
    assert resp.json()["is_income"] is True
    assert resp.json()["amount"] == 5000.00


@pytest.mark.integration
async def test_list_transactions(integration_client, account_id):
    """GET /transactions returns paginated list after creating one."""
    # Create a transaction first
    await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-10",
            "payee": "Grocery Store",
            "amount": -85.50,
            "account_id": account_id,
        },
    )

    resp = await integration_client.get("/transactions")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 1
    assert "items" in body


@pytest.mark.integration
async def test_update_transaction(integration_client, account_id):
    """PUT /transactions/{id} updates and returns the transaction."""
    create = await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-10",
            "payee": "Old Payee",
            "amount": -100,
            "account_id": account_id,
        },
    )
    tx_id = create.json()["id"]

    resp = await integration_client.put(
        f"/transactions/{tx_id}",
        json={
            "payee": "New Payee",
            "amount": -200,
        },
    )
    assert resp.status_code == 200
    assert resp.json()["payee"] == "New Payee"
    assert resp.json()["amount"] == -200


@pytest.mark.integration
async def test_delete_transaction(integration_client, account_id):
    """DELETE /transactions/{id} soft-deletes and returns 204."""
    create = await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-10",
            "payee": "To Delete",
            "amount": -50,
            "account_id": account_id,
        },
    )
    tx_id = create.json()["id"]

    resp = await integration_client.delete(f"/transactions/{tx_id}")
    assert resp.status_code == 204
