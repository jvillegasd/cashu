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
            "notes": "March rent",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["payee"] == "Landlord"
    assert body["amount"] == -1500.00
    assert body["account_id"] == account_id
    assert body["category_id"] == category_id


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


@pytest.mark.integration
async def test_get_transaction_by_id(integration_client, account_id):
    """GET /transactions/{id} returns the specific transaction."""
    create = await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-10",
            "payee": "ById Test",
            "amount": -42.00,
            "account_id": account_id,
        },
    )
    tx_id = create.json()["id"]

    resp = await integration_client.get(f"/transactions/{tx_id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == tx_id
    assert body["payee"] == "ById Test"
    assert body["account"]["id"] == account_id


@pytest.mark.integration
async def test_get_transaction_not_found(integration_client):
    """GET /transactions/999999 returns 404."""
    resp = await integration_client.get("/transactions/999999")
    assert resp.status_code == 404


@pytest.mark.integration
async def test_filter_by_date_range(integration_client, account_id):
    """Filter transactions by date range."""
    await integration_client.post(
        "/transactions",
        json={
            "date": "2024-01-15",
            "payee": "January",
            "amount": -10,
            "account_id": account_id,
        },
    )
    await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-15",
            "payee": "March",
            "amount": -20,
            "account_id": account_id,
        },
    )

    resp = await integration_client.get(
        "/transactions?date[ge]=2024-03-01&date[le]=2024-03-31"
    )
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert item["date"] >= "2024-03-01"
        assert item["date"] <= "2024-03-31"


@pytest.mark.integration
async def test_filter_by_payee_ilike(integration_client, account_id):
    """Filter transactions by payee pattern."""
    await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-10",
            "payee": "Amazon Purchase",
            "amount": -50,
            "account_id": account_id,
        },
    )

    resp = await integration_client.get("/transactions?payee[ilike]=%25Amazon%25")
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert "amazon" in item["payee"].lower()


@pytest.mark.integration
async def test_filter_by_amount_range(integration_client, account_id):
    """Filter transactions by amount range."""
    await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-10",
            "payee": "Small",
            "amount": -25,
            "account_id": account_id,
        },
    )
    await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-10",
            "payee": "Big",
            "amount": -5000,
            "account_id": account_id,
        },
    )

    resp = await integration_client.get("/transactions?amount[ge]=-100&amount[le]=-10")
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert -100 <= item["amount"] <= -10


@pytest.mark.integration
async def test_filter_recurrent_id_is_null(integration_client, account_id):
    """Filter for transactions without a recurrent link."""
    await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-10",
            "payee": "No Recurrent",
            "amount": -10,
            "account_id": account_id,
        },
    )

    resp = await integration_client.get("/transactions?recurrent_id[is_null]=true")
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert item["recurrent_id"] is None


@pytest.mark.integration
async def test_soft_delete_excludes_from_list(integration_client, account_id):
    """Deleted transaction does not appear in list."""
    create = await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-10",
            "payee": "Ghost",
            "amount": -1,
            "account_id": account_id,
        },
    )
    tx_id = create.json()["id"]
    await integration_client.delete(f"/transactions/{tx_id}")

    resp = await integration_client.get("/transactions")
    ids = [item["id"] for item in resp.json()["items"]]
    assert tx_id not in ids


@pytest.mark.integration
async def test_soft_delete_returns_404_on_get(integration_client, account_id):
    """Deleted transaction returns 404 on get by ID."""
    create = await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-10",
            "payee": "Ghost2",
            "amount": -1,
            "account_id": account_id,
        },
    )
    tx_id = create.json()["id"]
    await integration_client.delete(f"/transactions/{tx_id}")

    resp = await integration_client.get(f"/transactions/{tx_id}")
    assert resp.status_code == 404
