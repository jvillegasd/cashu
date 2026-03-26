"""Integration tests for recurrent transaction CRUD endpoints."""

import pytest


@pytest.mark.integration
async def test_create_recurrent(integration_client, account_id, category_id):
    """POST /recurrent-transactions creates a recurrent item and returns 201."""
    resp = await integration_client.post(
        "/recurrent-transactions",
        json={
            "merchant": "Netflix",
            "cadence": "monthly",
            "anchor_date": "2024-04-15",
            "start_date": "2024-04-15",
            "expected_amount": 15.99,
            "category_id": category_id,
            "account_id": account_id,
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["merchant"] == "Netflix"
    assert body["cadence"] == "monthly"
    assert body["expected_amount"] == 15.99
    assert body["status"] == "active"


@pytest.mark.integration
async def test_list_recurrent(integration_client, account_id, category_id):
    """GET /recurrent-transactions returns paginated list."""
    await integration_client.post(
        "/recurrent-transactions",
        json={
            "merchant": "Spotify",
            "cadence": "monthly",
            "anchor_date": "2024-04-01",
            "start_date": "2024-04-01",
            "expected_amount": 9.99,
            "category_id": category_id,
            "account_id": account_id,
        },
    )

    resp = await integration_client.get("/recurrent-transactions")
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1


@pytest.mark.integration
async def test_update_recurrent(integration_client, account_id, category_id):
    """PUT /recurrent-transactions/{id} updates and returns the item."""
    create = await integration_client.post(
        "/recurrent-transactions",
        json={
            "merchant": "Old Service",
            "cadence": "monthly",
            "anchor_date": "2024-04-01",
            "start_date": "2024-04-01",
            "expected_amount": 10.00,
            "category_id": category_id,
            "account_id": account_id,
        },
    )
    rt_id = create.json()["id"]

    resp = await integration_client.put(
        f"/recurrent-transactions/{rt_id}",
        json={
            "merchant": "New Service",
            "expected_amount": 20.00,
        },
    )
    assert resp.status_code == 200
    assert resp.json()["merchant"] == "New Service"
    assert resp.json()["expected_amount"] == 20.00


@pytest.mark.integration
async def test_delete_recurrent(integration_client, account_id, category_id):
    """DELETE /recurrent-transactions/{id} soft-deletes and returns 204."""
    create = await integration_client.post(
        "/recurrent-transactions",
        json={
            "merchant": "To Delete",
            "cadence": "weekly",
            "anchor_date": "2024-04-01",
            "start_date": "2024-04-01",
            "expected_amount": 5.00,
            "category_id": category_id,
            "account_id": account_id,
        },
    )
    rt_id = create.json()["id"]

    resp = await integration_client.delete(f"/recurrent-transactions/{rt_id}")
    assert resp.status_code == 204
