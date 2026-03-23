"""Integration tests for category and category group CRUD endpoints."""

import pytest


@pytest.mark.integration
async def test_create_category_group(integration_client):
    """POST /category-groups creates a group and returns 201."""
    resp = await integration_client.post(
        "/category-groups",
        json={
            "name": "Lifestyle",
            "description": "Day-to-day expenses",
            "treat_as_income": False,
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "Lifestyle"
    assert body["treat_as_income"] is False
    assert "categories" in body
    assert body["categories"] == []


@pytest.mark.integration
async def test_list_category_groups(integration_client):
    """GET /category-groups returns paginated list with nested categories."""
    resp = await integration_client.get("/category-groups")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 1
    # Seeded Housing group should have Rent category nested
    housing = next(g for g in body["items"] if g["name"] == "Housing")
    assert len(housing["categories"]) >= 1
    assert housing["categories"][0]["name"] == "Rent"


@pytest.mark.integration
async def test_update_category_group(integration_client, category_group_id):
    """PUT /category-groups/{id} updates and returns the group."""
    resp = await integration_client.put(
        f"/category-groups/{category_group_id}",
        json={
            "hidden": True,
        },
    )
    assert resp.status_code == 200
    assert resp.json()["hidden"] is True


@pytest.mark.integration
async def test_delete_category_group(integration_client, category_group_id):
    """DELETE /category-groups/{id} soft-deletes and returns 204."""
    resp = await integration_client.delete(f"/category-groups/{category_group_id}")
    assert resp.status_code == 204


@pytest.mark.integration
async def test_create_category(integration_client, category_group_id):
    """POST /categories creates a category and returns 201."""
    resp = await integration_client.post(
        "/categories",
        json={
            "name": "Groceries",
            "description": "Food and supplies",
            "category_group_id": category_group_id,
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "Groceries"
    assert body["category_group_id"] == category_group_id


@pytest.mark.integration
async def test_create_standalone_category(integration_client):
    """POST /categories without group_id creates an ungrouped category."""
    resp = await integration_client.post(
        "/categories",
        json={
            "name": "Miscellaneous",
        },
    )
    assert resp.status_code == 201
    assert resp.json()["category_group_id"] is None


@pytest.mark.integration
async def test_list_categories(integration_client):
    """GET /categories returns paginated flat list."""
    resp = await integration_client.get("/categories")
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1


@pytest.mark.integration
async def test_update_category(integration_client, category_id):
    """PUT /categories/{id} updates and returns the category."""
    resp = await integration_client.put(
        f"/categories/{category_id}",
        json={
            "name": "Monthly Rent",
        },
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Monthly Rent"


@pytest.mark.integration
async def test_delete_category(integration_client, category_id):
    """DELETE /categories/{id} soft-deletes and returns 204."""
    resp = await integration_client.delete(f"/categories/{category_id}")
    assert resp.status_code == 204
