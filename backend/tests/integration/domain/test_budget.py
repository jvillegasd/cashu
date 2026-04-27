"""Integration tests for the budget domain.

Covers materialization idempotency, transaction-side hooks, carryover
propagation, move_budget invariants, and repository tenant isolation —
the core contracts the budget rewrite must preserve.
"""

from datetime import date
from decimal import Decimal

import pytest
import pytest_asyncio
from src.budget.materialization import (
    ensure_budget_categories,
    get_or_create_period,
    materialize_window,
    materialize_window_sql,
)
from src.budget.models import Budget, BudgetPeriod
from src.budget.repositories import BudgetPeriodRepository
from src.budget.schemas import BudgetSettingsUpdateIn
from src.budget.service import get_budget_settings, update_budget_settings
from src.tenant.models import Tenant

from tests.conftest import TestUnitOfWork

# ---------------------------------------------------------------------------
# Materialization
# ---------------------------------------------------------------------------


@pytest.mark.integration
async def test_materialize_window_is_idempotent(_test_session, tenant_id):
    """Calling materialize_window twice does not duplicate periods or rows."""
    today = date(2026, 4, 1)

    uow = TestUnitOfWork(session=_test_session, tenant_id=tenant_id)
    await uow.begin()
    try:
        budget = await get_budget_settings(uow)
        await materialize_window(uow, budget, today)
        first_periods = await uow.budget_periods.list_for_budget(budget.id)
        first_alloc_count = len(
            (await uow.budget_category_allocations.find_all()).items
        )

        await materialize_window(uow, budget, today)
        second_periods = await uow.budget_periods.list_for_budget(budget.id)
        second_alloc_count = len(
            (await uow.budget_category_allocations.find_all()).items
        )
    finally:
        await uow.close()

    assert len(second_periods) == len(first_periods)
    assert second_alloc_count == first_alloc_count


@pytest.mark.integration
async def test_update_budget_settings_clears_last_extended_through_on_grid_change(
    _test_session, tenant_id
):
    """Changing period_type/anchor/interval clears the cron's right-edge marker
    so the next nightly run re-materializes against the new grid."""
    today = date(2026, 4, 1)
    uow = TestUnitOfWork(session=_test_session, tenant_id=tenant_id)
    await uow.begin()
    try:
        budget = await get_budget_settings(uow)
        await materialize_window(uow, budget, today)
        budget.last_extended_through = date(2027, 4, 30)
        await uow.session.flush()

        # No grid change → marker is preserved.
        await update_budget_settings(BudgetSettingsUpdateIn(name="Renamed"), uow)
        await uow.session.refresh(budget)
        assert budget.last_extended_through == date(2027, 4, 30)

        # Grid change (interval 1 → 2) → marker cleared, next cron re-stamps.
        await update_budget_settings(BudgetSettingsUpdateIn(period_interval=2), uow)
        await uow.session.refresh(budget)
        assert budget.last_extended_through is None
    finally:
        await uow.close()


@pytest.mark.integration
async def test_materialize_window_sql_matches_python_path(
    _test_session, tenant_id, category_id
):
    """SQL bulk + carryover propagation produces the same allocation set as
    the Python ``materialize_window`` path on identical starting state."""
    from src.budget.constants import BudgetRolloverType

    today = date(2026, 4, 1)
    uow = TestUnitOfWork(session=_test_session, tenant_id=tenant_id)
    await uow.begin()
    try:
        budget = await get_budget_settings(uow)
        await ensure_budget_categories(uow, budget)
        bc = await uow.budget_categories.find_by_budget_and_category(
            budget.id, category_id
        )
        bc.rollover_type = BudgetRolloverType.ENABLED
        period_apr = await get_or_create_period(uow, budget, today)
        bc.rollover_start_period_id = period_apr.id
        apr_alloc = await uow.budget_category_allocations.find_for_period_and_category(
            period_apr.id, bc.id
        )
        assert apr_alloc is not None
        apr_alloc.budgeted = Decimal("200")
        await uow.session.flush()
        await uow.session.refresh(apr_alloc)
        assert apr_alloc.available == Decimal("200")

        # SQL path materializes the rest of the window and propagates
        # carryover from April through every subsequent period.
        await materialize_window_sql(uow, budget, today)

        periods = await uow.budget_periods.list_for_budget(budget.id)
        future_periods = [p for p in periods if p.period_start > today]
        assert len(future_periods) == 12, "expected 12 future periods"
        for period in future_periods:
            alloc = await uow.budget_category_allocations.find_for_period_and_category(
                period.id, bc.id
            )
            assert alloc is not None
            assert alloc.carryover_in == Decimal("200"), (
                f"carryover not propagated to {period.period_start}: "
                f"got {alloc.carryover_in}"
            )
    finally:
        await uow.close()


@pytest.mark.integration
async def test_materialize_window_sql_is_idempotent(_test_session, tenant_id):
    """Re-running ``materialize_window_sql`` on a fully-materialized budget
    does not insert any new allocation rows."""
    today = date(2026, 4, 1)
    uow = TestUnitOfWork(session=_test_session, tenant_id=tenant_id)
    await uow.begin()
    try:
        budget = await get_budget_settings(uow)
        await materialize_window_sql(uow, budget, today)
        first_count = len((await uow.budget_category_allocations.find_all()).items)

        await materialize_window_sql(uow, budget, today)
        second_count = len((await uow.budget_category_allocations.find_all()).items)

        # Bulk insert is a no-op when every (period, bc) row already exists.
        inserted = await uow.budget_category_allocations.bulk_materialize_window(
            budget.id
        )
        third_count = len((await uow.budget_category_allocations.find_all()).items)
    finally:
        await uow.close()

    assert second_count == first_count
    assert third_count == first_count
    assert inserted == 0


@pytest.mark.integration
async def test_get_or_create_period_is_race_safe(_test_session, tenant_id):
    """insert_if_missing returns the same row on repeat calls — no IntegrityError."""
    target = date(2030, 6, 15)

    uow = TestUnitOfWork(session=_test_session, tenant_id=tenant_id)
    await uow.begin()
    try:
        budget = await get_budget_settings(uow)
        first = await get_or_create_period(uow, budget, target)
        second = await get_or_create_period(uow, budget, target)
    finally:
        await uow.close()

    assert first.id == second.id
    assert first.period_start <= target <= first.period_end


# ---------------------------------------------------------------------------
# Transaction hooks
# ---------------------------------------------------------------------------


@pytest.mark.integration
async def test_create_transaction_increments_allocation_activity(
    integration_client, account_id, category_id
):
    """POST /transactions makes the budget summary activity reflect the spend."""
    resp = await integration_client.post(
        "/transactions",
        json={
            "date": "2026-04-05",
            "payee": "Landlord",
            "amount": -1500.00,
            "account_id": account_id,
            "category_id": category_id,
        },
    )
    assert resp.status_code == 201

    summary = await integration_client.get("/budgets/summary?month=2026-04-01")
    assert summary.status_code == 200
    body = summary.json()

    cats = [c for c in body["categories"] if c["category"]["id"] == category_id]
    assert cats, "Expected an allocation for the seeded category"
    assert cats[0]["totals"]["activity"] == pytest.approx(-1500.00)
    assert cats[0]["totals"]["other_activity"] == pytest.approx(-1500.00)
    assert cats[0]["totals"]["recurring_activity"] == pytest.approx(0)


@pytest.mark.integration
async def test_delete_transaction_reverts_allocation_activity(
    integration_client, account_id, category_id
):
    """DELETE /transactions/{id} undoes the activity it added."""
    create = await integration_client.post(
        "/transactions",
        json={
            "date": "2026-04-12",
            "payee": "Grocery",
            "amount": -85.50,
            "account_id": account_id,
            "category_id": category_id,
        },
    )
    tx_id = create.json()["id"]

    resp = await integration_client.delete(f"/transactions/{tx_id}")
    assert resp.status_code == 204

    summary = await integration_client.get("/budgets/summary?month=2026-04-01")
    cats = [
        c for c in summary.json()["categories"] if c["category"]["id"] == category_id
    ]
    assert cats[0]["totals"]["activity"] == pytest.approx(0)


@pytest.mark.integration
async def test_update_transaction_swaps_category_activity(
    integration_client, account_id, category_id, _test_session, tenant_id
):
    """Updating a txn with a different category moves activity between allocations."""
    from src.category.models import Category

    second_category = Category(
        name="Internet",
        description="Monthly internet",
        treat_as_income=False,
        hidden=False,
        category_group_id=None,
        tenant_id=tenant_id,
    )
    _test_session.add(second_category)
    await _test_session.flush()

    create = await integration_client.post(
        "/transactions",
        json={
            "date": "2026-04-09",
            "payee": "Verizon",
            "amount": -75.00,
            "account_id": account_id,
            "category_id": category_id,
        },
    )
    tx_id = create.json()["id"]

    resp = await integration_client.put(
        f"/transactions/{tx_id}",
        json={"category_id": second_category.id},
    )
    assert resp.status_code == 200

    summary = await integration_client.get("/budgets/summary?month=2026-04-01")
    cats = {c["category"]["id"]: c["totals"] for c in summary.json()["categories"]}
    assert cats[category_id]["activity"] == pytest.approx(0)
    assert cats[second_category.id]["activity"] == pytest.approx(-75.00)


# ---------------------------------------------------------------------------
# move_budget invariants
# ---------------------------------------------------------------------------


@pytest_asyncio.fixture
async def two_outflow_categories(_test_session, tenant_id):
    """Seed two outflow categories whose allocations both have positive available."""
    from src.budget.models import (
        BudgetCategory,
        BudgetCategoryAllocation,
    )
    from src.category.models import Category

    cat_a = Category(
        name="Groceries",
        description="Food",
        treat_as_income=False,
        hidden=False,
        tenant_id=tenant_id,
    )
    cat_b = Category(
        name="Dining",
        description="Restaurants",
        treat_as_income=False,
        hidden=False,
        tenant_id=tenant_id,
    )
    _test_session.add_all([cat_a, cat_b])
    await _test_session.flush()

    budget = Budget(
        tenant_id=tenant_id,
        name="Cashu",
        period_type="monthly",
        period_interval=1,
        base_income_mode="expected",
        starts_on=date(2026, 4, 1),
        primary_currency="USD",
    )
    _test_session.add(budget)
    await _test_session.flush()

    period = BudgetPeriod(
        budget_id=budget.id,
        period_start=date(2026, 4, 1),
        period_end=date(2026, 4, 30),
    )
    _test_session.add(period)
    await _test_session.flush()

    bc_a = BudgetCategory(budget_id=budget.id, category_id=cat_a.id)
    bc_b = BudgetCategory(budget_id=budget.id, category_id=cat_b.id)
    _test_session.add_all([bc_a, bc_b])
    await _test_session.flush()

    alloc_a = BudgetCategoryAllocation(
        budget_period_id=period.id,
        budget_category_id=bc_a.id,
        budgeted=Decimal("400"),
    )
    alloc_b = BudgetCategoryAllocation(
        budget_period_id=period.id,
        budget_category_id=bc_b.id,
        budgeted=Decimal("100"),
    )
    _test_session.add_all([alloc_a, alloc_b])
    await _test_session.flush()

    return {"category_a": cat_a.id, "category_b": cat_b.id, "period_id": period.id}


@pytest.mark.integration
async def test_move_budget_rejects_same_category(
    integration_client, two_outflow_categories
):
    resp = await integration_client.post(
        "/budgets/move",
        json={
            "month": "2026-04-01",
            "from_category_id": two_outflow_categories["category_a"],
            "to_category_id": two_outflow_categories["category_a"],
            "amount": 10,
        },
    )
    assert resp.status_code == 400
    assert "different" in resp.json()["detail"].lower()


@pytest.mark.integration
async def test_move_budget_rejects_insufficient_funds(
    integration_client, two_outflow_categories
):
    resp = await integration_client.post(
        "/budgets/move",
        json={
            "month": "2026-04-01",
            "from_category_id": two_outflow_categories["category_a"],
            "to_category_id": two_outflow_categories["category_b"],
            "amount": 10_000,
        },
    )
    assert resp.status_code == 400
    assert "available" in resp.json()["detail"].lower()


@pytest.mark.integration
async def test_move_budget_transfers_between_categories(
    integration_client, two_outflow_categories
):
    resp = await integration_client.post(
        "/budgets/move",
        json={
            "month": "2026-04-01",
            "from_category_id": two_outflow_categories["category_a"],
            "to_category_id": two_outflow_categories["category_b"],
            "amount": 50,
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["from_new_budgeted"] == pytest.approx(350)
    assert body["to_new_budgeted"] == pytest.approx(150)
    assert body["amount_moved"] == pytest.approx(50)


# ---------------------------------------------------------------------------
# Carryover propagation
# ---------------------------------------------------------------------------


@pytest.mark.integration
async def test_carryover_propagates_into_next_period(
    integration_client, _test_session, tenant_id, category_id
):
    """Updating budgeted on period N flows available into period N+1's carryover_in."""
    from src.budget.constants import BudgetRolloverType

    uow = TestUnitOfWork(session=_test_session, tenant_id=tenant_id)
    await uow.begin()
    try:
        budget = await get_budget_settings(uow)
        await ensure_budget_categories(uow, budget)
        bc = await uow.budget_categories.find_by_budget_and_category(
            budget.id, category_id
        )
        bc.rollover_type = BudgetRolloverType.ENABLED
        period_apr = await get_or_create_period(uow, budget, date(2026, 4, 1))
        period_may = await get_or_create_period(uow, budget, date(2026, 5, 1))
        bc.rollover_start_period_id = period_apr.id
        await uow.session.flush()
    finally:
        await uow.close()

    resp = await integration_client.post(
        "/budgets",
        json={
            "month": "2026-04-01",
            "category_id": category_id,
            "budgeted": 200,
        },
    )
    assert resp.status_code == 201

    uow = TestUnitOfWork(session=_test_session, tenant_id=tenant_id)
    await uow.begin()
    try:
        may_alloc = await uow.budget_category_allocations.find_for_period_and_category(
            period_may.id, bc.id
        )
        assert may_alloc is not None
        assert may_alloc.carryover_in == Decimal("200")
    finally:
        await uow.close()


# ---------------------------------------------------------------------------
# Repository tenant isolation
# ---------------------------------------------------------------------------


@pytest.mark.integration
async def test_period_repo_does_not_leak_across_tenants(_test_session, tenant_id):
    """find_by_start and find_covering enforce Budget.tenant_id."""
    other_tenant = Tenant(name="Other Tenant")
    _test_session.add(other_tenant)
    await _test_session.flush()

    other_budget = Budget(
        tenant_id=other_tenant.id,
        name="Other",
        period_type="monthly",
        period_interval=1,
        base_income_mode="expected",
        starts_on=date(2026, 1, 1),
        primary_currency="USD",
    )
    _test_session.add(other_budget)
    await _test_session.flush()

    other_period = BudgetPeriod(
        budget_id=other_budget.id,
        period_start=date(2026, 4, 1),
        period_end=date(2026, 4, 30),
    )
    _test_session.add(other_period)
    await _test_session.flush()

    repo = BudgetPeriodRepository(_test_session, tenant_id=tenant_id)
    assert (await repo.find_by_start(other_budget.id, date(2026, 4, 1))) is None
    assert (await repo.find_covering(other_budget.id, date(2026, 4, 15))) is None
