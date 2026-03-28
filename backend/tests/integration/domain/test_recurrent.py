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


@pytest.mark.integration
async def test_burn_endpoint(integration_client, dashboard_test_data):
    """GET /recurrent-transactions/burn returns monthly burn totals."""
    resp = await integration_client.get("/recurrent-transactions/burn")
    assert resp.status_code == 200
    body = resp.json()
    assert "total_income" in body
    assert "total_expenses" in body
    assert "current_month_paid" in body
    assert "previous_month_paid" in body
    assert isinstance(body["total_income"], (int, float))
    assert isinstance(body["total_expenses"], (int, float))


@pytest.mark.integration
async def test_list_with_cycle_date(
    integration_client, dashboard_test_data, account_id, category_id
):
    """GET /recurrent-transactions?cycle_date=2024-03-01 enriches with cycles."""
    create_rec = await integration_client.post(
        "/recurrent-transactions",
        json={
            "merchant": "CycleTest",
            "cadence": "monthly",
            "anchor_date": "2024-03-01",
            "start_date": "2024-03-01",
            "expected_amount": 99.99,
            "category_id": category_id,
            "account_id": account_id,
        },
    )
    rec_id = create_rec.json()["id"]

    await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-01",
            "payee": "CycleTest Payment",
            "amount": -99.99,
            "account_id": account_id,
            "recurrent_id": rec_id,
        },
    )

    resp = await integration_client.get("/recurrent-transactions?cycle_date=2024-03-01")
    assert resp.status_code == 200
    items = resp.json()["items"]
    rec = next(r for r in items if r["id"] == rec_id)
    assert "cycles" in rec
    assert len(rec["cycles"]) >= 1
    cycle = rec["cycles"][0]
    assert cycle["is_paid"] is True
    assert cycle["billing_date"] is not None


@pytest.mark.integration
async def test_list_without_cycle_date_includes_cycles(
    integration_client, account_id, category_id
):
    """GET /recurrent-transactions without cycle_date still returns cycles."""
    await integration_client.post(
        "/recurrent-transactions",
        json={
            "merchant": "DefaultCycle",
            "cadence": "monthly",
            "anchor_date": "2024-03-01",
            "start_date": "2024-03-01",
            "expected_amount": 10.00,
            "category_id": category_id,
            "account_id": account_id,
        },
    )
    resp = await integration_client.get("/recurrent-transactions")
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert "cycles" in item
