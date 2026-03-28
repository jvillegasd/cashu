"""Integration tests for dashboard endpoints."""

import pytest


@pytest.mark.integration
async def test_summary_returns_income_and_expenses(
    integration_client, dashboard_test_data
):
    """GET /dashboard/summary?month=2024-03 returns correct totals."""
    resp = await integration_client.get("/dashboard/summary?month=2024-03")
    assert resp.status_code == 200
    body = resp.json()
    assert body["income_earned"] == 5000.0
    assert body["expenses_recurring"] > 0
    assert body["expenses_other"] > 0
    assert body["current_net"] != 0
    assert isinstance(body["expenses_by_group"], list)
    group_names = [g["group"] for g in body["expenses_by_group"]]
    assert "Housing" in group_names


@pytest.mark.integration
async def test_summary_no_month_defaults_to_current(
    integration_client, dashboard_test_data
):
    """GET /dashboard/summary without month param returns 200."""
    resp = await integration_client.get("/dashboard/summary")
    assert resp.status_code == 200
    body = resp.json()
    assert "income_earned" in body
    assert "expenses_recurring" in body


@pytest.mark.integration
async def test_summary_hidden_categories_excluded(
    integration_client, dashboard_test_data
):
    """Hidden category groups should not appear in expenses_by_group."""
    resp = await integration_client.get("/dashboard/summary?month=2024-03")
    body = resp.json()
    group_names = [g["group"] for g in body["expenses_by_group"]]
    assert "Internal" not in group_names


@pytest.mark.integration
async def test_breakdown_returns_income_and_expense_groups(
    integration_client, dashboard_test_data
):
    """GET /dashboard/breakdown?month=2024-03 returns grouped data."""
    resp = await integration_client.get("/dashboard/breakdown?month=2024-03")
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body["income"], list)
    assert isinstance(body["expenses"], list)
    income_cats = [i["category"] for i in body["income"]]
    assert "Employment" in income_cats
    for item in body["expenses"]:
        assert "actual" in item
        assert "budgeted" in item
        assert "percent_total" in item


@pytest.mark.integration
async def test_breakdown_budget_amounts_populated(
    integration_client, dashboard_test_data
):
    """Budget allocation for Rent category appears in breakdown."""
    resp = await integration_client.get("/dashboard/breakdown?month=2024-03")
    body = resp.json()
    housing = next((e for e in body["expenses"] if e["category"] == "Housing"), None)
    assert housing is not None
    assert housing["budgeted"] == 1500.0


@pytest.mark.integration
async def test_upcoming_returns_list(integration_client, dashboard_test_data):
    """GET /dashboard/upcoming returns a list with expected fields."""
    resp = await integration_client.get("/dashboard/upcoming")
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body, list)
    for item in body:
        assert "id" in item
        assert "name" in item
        assert "date" in item
        assert "amount" in item
        assert "is_income" in item


@pytest.mark.integration
async def test_upcoming_sorted_by_date(integration_client, dashboard_test_data):
    """Upcoming payments are sorted by date ascending."""
    resp = await integration_client.get("/dashboard/upcoming")
    dates = [item["date"] for item in resp.json()]
    assert dates == sorted(dates)
