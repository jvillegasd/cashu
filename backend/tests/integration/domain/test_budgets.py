"""Integration tests for budget allocation CRUD endpoints."""

import pytest


@pytest.mark.integration
async def test_create_budget(integration_client, category_id):
    """POST /budgets creates a budget allocation and returns 201."""
    resp = await integration_client.post(
        "/budgets",
        json={
            "month": "2024-03-01",
            "budgeted": 1500.00,
            "category_id": category_id,
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["budgeted"] == 1500.00
    assert body["category_id"] == category_id
    assert body["activity"] == 0
    assert body["available"] == 0


@pytest.mark.integration
async def test_list_budgets(integration_client, category_id):
    """GET /budgets returns paginated list after creating one."""
    await integration_client.post(
        "/budgets",
        json={
            "month": "2024-03-01",
            "budgeted": 500.00,
            "category_id": category_id,
        },
    )

    resp = await integration_client.get("/budgets")
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1


@pytest.mark.integration
async def test_update_budget(integration_client, category_id):
    """PUT /budgets/{id} updates the budgeted amount."""
    create = await integration_client.post(
        "/budgets",
        json={
            "month": "2024-03-01",
            "budgeted": 500.00,
            "category_id": category_id,
        },
    )
    budget_id = create.json()["id"]

    resp = await integration_client.put(
        f"/budgets/{budget_id}",
        json={
            "budgeted": 750.00,
        },
    )
    assert resp.status_code == 200
    assert resp.json()["budgeted"] == 750.00


@pytest.mark.integration
async def test_delete_budget(integration_client, category_id):
    """DELETE /budgets/{id} soft-deletes and returns 204."""
    create = await integration_client.post(
        "/budgets",
        json={
            "month": "2024-03-01",
            "budgeted": 100.00,
            "category_id": category_id,
        },
    )
    budget_id = create.json()["id"]

    resp = await integration_client.delete(f"/budgets/{budget_id}")
    assert resp.status_code == 204


@pytest.mark.integration
async def test_copy_budget(integration_client, category_id):
    """POST /budgets/copy copies budgets from source to target month."""
    # Create a budget in the source month
    await integration_client.post(
        "/budgets",
        json={
            "month": "2024-02-01",
            "budgeted": 1000.00,
            "category_id": category_id,
        },
    )

    resp = await integration_client.post(
        "/budgets/copy",
        json={
            "source_month": "2024-02-01",
            "target_month": "2024-03-01",
            "overwrite": False,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body, list)
    assert len(body) >= 1
    assert body[0]["budgeted"] == 1000.00
