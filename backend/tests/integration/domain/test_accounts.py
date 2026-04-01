"""Integration tests for account CRUD endpoints."""

import pytest


@pytest.mark.integration
async def test_create_account(integration_client):
    """POST /accounts creates a new account and returns 201."""
    resp = await integration_client.post(
        "/accounts",
        json={
            "name": "New Savings",
            "type": "cash",
            "balance": 2500.00,
            "currency": "USD",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "New Savings"
    assert body["type"] == "cash"
    assert body["balance"] == 2500.00
    assert body["status"] == "active"
    assert "id" in body
    assert "created_at" in body


@pytest.mark.integration
async def test_list_accounts(integration_client):
    """GET /accounts returns paginated list including seeded account."""
    resp = await integration_client.get("/accounts")
    assert resp.status_code == 200
    body = resp.json()
    assert "items" in body
    assert body["total"] >= 1
    assert body["items"][0]["name"] == "Test Checking"


@pytest.mark.integration
async def test_get_account_by_id(integration_client, account_id):
    """GET /accounts/{id} returns the specific account."""
    resp = await integration_client.get(f"/accounts/{account_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == account_id


@pytest.mark.integration
async def test_update_account(integration_client, account_id):
    """PUT /accounts/{id} updates fields and returns the updated account."""
    resp = await integration_client.put(
        f"/accounts/{account_id}",
        json={
            "name": "Renamed Checking",
            "balance": 9999.99,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "Renamed Checking"
    assert body["balance"] == 9999.99


@pytest.mark.integration
async def test_delete_account_with_delete_mode(integration_client):
    """POST /accounts/{id}/delete with mode=delete hard-deletes account."""
    # Create a second account so we have at least 2
    create = await integration_client.post(
        "/accounts",
        json={"name": "To Delete", "type": "cash"},
    )
    acc_id = create.json()["id"]

    resp = await integration_client.post(
        f"/accounts/{acc_id}/delete",
        json={"mode": "delete"},
    )
    assert resp.status_code == 200

    # Should no longer be accessible
    resp = await integration_client.get(f"/accounts/{acc_id}")
    assert resp.status_code == 404


@pytest.mark.integration
async def test_create_account_invalid_type(integration_client):
    """POST /accounts with invalid type returns 422."""
    resp = await integration_client.post(
        "/accounts",
        json={
            "name": "Bad",
            "type": "checking",
        },
    )
    assert resp.status_code == 422


@pytest.mark.integration
async def test_filter_by_type(integration_client):
    """Filter accounts by type."""
    await integration_client.post(
        "/accounts",
        json={"name": "Credit Card", "type": "credit", "balance": -500},
    )

    resp = await integration_client.get("/accounts?type[eq]=cash")
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert item["type"] == "cash"


@pytest.mark.integration
async def test_filter_by_name_ilike(integration_client):
    """Filter accounts by name pattern."""
    resp = await integration_client.get("/accounts?name[ilike]=%25Check%25")
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert "check" in item["name"].lower()


@pytest.mark.integration
async def test_filter_by_status(integration_client):
    """Filter accounts by status."""
    resp = await integration_client.get("/accounts?status[eq]=active")
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert item["status"] == "active"


@pytest.mark.integration
async def test_delete_account_returns_404_on_get_by_id(integration_client):
    """Hard-deleted account returns 404 on get by ID."""
    create = await integration_client.post(
        "/accounts",
        json={"name": "To Delete By ID", "type": "cash"},
    )
    acc_id = create.json()["id"]

    await integration_client.post(
        f"/accounts/{acc_id}/delete",
        json={"mode": "delete"},
    )

    resp = await integration_client.get(f"/accounts/{acc_id}")
    assert resp.status_code == 404


@pytest.mark.integration
async def test_create_account_has_is_default_field(integration_client):
    """Account response includes is_default field."""
    resp = await integration_client.post(
        "/accounts",
        json={"name": "Default Test", "type": "cash"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert "is_default" in body


@pytest.mark.integration
async def test_delete_preview(integration_client):
    """GET /accounts/{id}/delete-preview returns item counts."""
    create = await integration_client.post(
        "/accounts",
        json={"name": "Preview Test", "type": "cash"},
    )
    acc_id = create.json()["id"]

    resp = await integration_client.get(f"/accounts/{acc_id}/delete-preview")
    assert resp.status_code == 200
    body = resp.json()
    assert "transactions_count" in body
    assert "recurrent_count" in body


@pytest.mark.integration
async def test_cannot_delete_last_account(integration_client):
    """Cannot delete the only remaining account."""
    # Get all accounts, delete all except one
    resp = await integration_client.get("/accounts?page=-1")
    items = resp.json()["items"]
    if len(items) == 1:
        resp = await integration_client.post(
            f"/accounts/{items[0]['id']}/delete",
            json={"mode": "delete"},
        )
        assert resp.status_code == 400
