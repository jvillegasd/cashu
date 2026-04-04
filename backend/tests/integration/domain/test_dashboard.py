"""Integration tests for dashboard endpoints.

Tests cover the SQL aggregation logic that replaced the Python-side
_is_income_category() and _is_trackable() helpers, ensuring:
- Income detection via category.treat_as_income and group.treat_as_income
- Hidden category/group exclusion from totals
- Recurring vs non-recurring expense classification
- Uncategorized transaction handling
- Correct grouping in breakdown view
"""

import pytest


# ---------------------------------------------------------------------------
# Endpoint tests (existing)
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# Income detection tests (replace removed TestIsIncomeCategory unit tests)
# ---------------------------------------------------------------------------


@pytest.mark.integration
async def test_summary_income_from_category_treat_as_income(
    integration_client, dashboard_test_data
):
    """Transactions on a category with treat_as_income=True count as income."""
    resp = await integration_client.get("/dashboard/summary?month=2024-03")
    body = resp.json()
    # The salary txn (5000) on Salary category (treat_as_income=True) is income
    assert body["income_earned"] == 5000.0


@pytest.mark.integration
async def test_summary_income_from_group_treat_as_income(
    integration_client, dashboard_test_data
):
    """Income group's treat_as_income propagates to its categories in aggregation."""
    resp = await integration_client.get("/dashboard/breakdown?month=2024-03")
    body = resp.json()
    # Employment group has treat_as_income=True; its Salary category shows in income
    income_cats = [i["category"] for i in body["income"]]
    assert "Employment" in income_cats


@pytest.mark.integration
async def test_summary_non_income_excluded_from_income_earned(
    integration_client, dashboard_test_data
):
    """Expense transactions (Housing) do not appear in income_earned."""
    resp = await integration_client.get("/dashboard/summary?month=2024-03")
    body = resp.json()
    # Rent (-1500) and Groceries (-200) are expenses, not income
    assert body["income_earned"] == 5000.0  # Only the salary


# ---------------------------------------------------------------------------
# Hidden/trackable tests (replace removed TestIsTrackable unit tests)
# ---------------------------------------------------------------------------


@pytest.mark.integration
async def test_summary_hidden_group_transactions_excluded_from_totals(
    integration_client, dashboard_aggregation_data
):
    """Transactions on hidden groups are excluded from all summary totals."""
    resp = await integration_client.get("/dashboard/summary?month=2024-03")
    body = resp.json()
    # Hidden group "Internal" has a -999 transaction; it must NOT appear anywhere
    group_names = [g["group"] for g in body["expenses_by_group"]]
    assert "Internal" not in group_names
    # Totals should reflect only visible expenses
    assert body["expenses_recurring"] == 1500.0
    # Groceries (200) + Ungrouped (50) = 250
    assert body["expenses_other"] == 250.0


@pytest.mark.integration
async def test_summary_hidden_category_transactions_excluded(
    integration_client, dashboard_aggregation_data
):
    """Transactions on a hidden category (even in visible group) are excluded."""
    resp = await integration_client.get("/dashboard/summary?month=2024-03")
    body = resp.json()
    # Hidden category "Secret Expense" has -777 transaction; excluded from totals
    # Visible expenses: Rent (1500) + Groceries (200) + Ungrouped (50) = 1750
    total_expenses = body["expenses_recurring"] + body["expenses_other"]
    assert total_expenses == 1750.0


@pytest.mark.integration
async def test_breakdown_hidden_group_excluded(
    integration_client, dashboard_aggregation_data
):
    """Hidden group does not appear in breakdown expense list."""
    resp = await integration_client.get("/dashboard/breakdown?month=2024-03")
    body = resp.json()
    expense_cats = [e["category"] for e in body["expenses"]]
    assert "Internal" not in expense_cats


@pytest.mark.integration
async def test_summary_visible_category_no_group_is_trackable(
    integration_client, dashboard_aggregation_data
):
    """Visible category without a group is still trackable and counted."""
    resp = await integration_client.get("/dashboard/summary?month=2024-03")
    body = resp.json()
    # "Ungrouped Expense" category (no group) has a -50 transaction
    assert body["expenses_other"] == 250.0  # Groceries (200) + Ungrouped (50)


# ---------------------------------------------------------------------------
# Recurring vs non-recurring classification tests
# ---------------------------------------------------------------------------


@pytest.mark.integration
async def test_summary_recurring_classification(
    integration_client, dashboard_test_data
):
    """Transactions with recurrent_id are classified as recurring expenses."""
    resp = await integration_client.get("/dashboard/summary?month=2024-03")
    body = resp.json()
    # Rent (-1500) has recurrent_id set -> recurring
    assert body["expenses_recurring"] == 1500.0
    # Groceries (-200) has no recurrent_id -> other
    assert body["expenses_other"] == 200.0


@pytest.mark.integration
async def test_summary_net_calculation(
    integration_client, dashboard_test_data
):
    """current_net equals income + expenses (negative amounts)."""
    resp = await integration_client.get("/dashboard/summary?month=2024-03")
    body = resp.json()
    # 5000 income + (-1500) recurring + (-200) other = 3300
    assert body["current_net"] == 3300.0


# ---------------------------------------------------------------------------
# Uncategorized transaction test
# ---------------------------------------------------------------------------


@pytest.mark.integration
async def test_summary_uncategorized_transaction_counted(
    integration_client, dashboard_uncategorized_data
):
    """Transactions without a category are still counted in expense totals."""
    resp = await integration_client.get("/dashboard/summary?month=2024-03")
    body = resp.json()
    # Uncategorized expense (-300) should appear in expenses_other
    assert body["expenses_other"] >= 300.0
    # "Uncategorized" should appear in expenses_by_group
    group_names = [g["group"] for g in body["expenses_by_group"]]
    assert "Uncategorized" in group_names
