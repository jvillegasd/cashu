from datetime import date

import pytest
from sqlalchemy import func, select
from src.budget_allocation.models import BudgetCarryover


async def _enable_rollover(integration_client, category_id: int) -> None:
    resp = await integration_client.put(
        f"/categories/{category_id}",
        json={
            "rollover_type": "same_category",
            "rollover_start_month": "2024-01-01",
        },
    )
    assert resp.status_code == 200


async def _create_budget(
    integration_client, month: str, budgeted: float, category_id: int
) -> None:
    resp = await integration_client.post(
        "/budgets",
        json={"month": month, "budgeted": budgeted, "category_id": category_id},
    )
    assert resp.status_code == 201


async def _create_transaction(
    integration_client,
    account_id: int,
    category_id: int,
    tx_date: str,
    amount: float,
    payee: str,
) -> None:
    resp = await integration_client.post(
        "/transactions",
        json={
            "date": tx_date,
            "payee": payee,
            "amount": amount,
            "currency": "USD",
            "account_id": account_id,
            "category_id": category_id,
        },
    )
    assert resp.status_code == 201


async def _summary_for_category(
    integration_client, month: str, category_id: int
) -> dict:
    resp = await integration_client.get(f"/budgets/summary?month={month}")
    assert resp.status_code == 200
    body = resp.json()
    return next(
        cat for cat in body["categories"] if cat["category"]["id"] == category_id
    )


@pytest.mark.integration
async def test_budget_rollover_warms_snapshots_and_reuses_them(
    integration_client, _test_session, account_id, category_id
):
    await _enable_rollover(integration_client, category_id)
    await _create_budget(integration_client, "2024-01-01", 100.0, category_id)
    await _create_budget(integration_client, "2024-02-01", 50.0, category_id)
    await _create_transaction(
        integration_client,
        account_id,
        category_id,
        "2024-01-05",
        -20.0,
        "January spend",
    )
    await _create_transaction(
        integration_client,
        account_id,
        category_id,
        "2024-02-10",
        -100.0,
        "February spend",
    )

    march_cat = await _summary_for_category(
        integration_client, "2024-03-01", category_id
    )
    assert march_cat["totals"]["carryover"] == 30.0
    assert march_cat["totals"]["available"] == 30.0

    snapshot_count = await _test_session.scalar(
        select(func.count()).select_from(BudgetCarryover)
    )
    assert snapshot_count == 2

    march_cat_again = await _summary_for_category(
        integration_client, "2024-03-01", category_id
    )
    assert march_cat_again["totals"]["carryover"] == 30.0

    snapshot_count_again = await _test_session.scalar(
        select(func.count()).select_from(BudgetCarryover)
    )
    assert snapshot_count_again == 2


@pytest.mark.integration
async def test_backdated_transaction_rebuilds_future_rollover_snapshots(
    integration_client, _test_session, account_id, category_id
):
    await _enable_rollover(integration_client, category_id)
    await _create_budget(integration_client, "2024-01-01", 100.0, category_id)
    await _create_budget(integration_client, "2024-02-01", 50.0, category_id)
    await _create_transaction(
        integration_client,
        account_id,
        category_id,
        "2024-01-05",
        -20.0,
        "January spend",
    )
    await _create_transaction(
        integration_client,
        account_id,
        category_id,
        "2024-02-10",
        -100.0,
        "February spend",
    )

    march_cat = await _summary_for_category(
        integration_client, "2024-03-01", category_id
    )
    assert march_cat["totals"]["carryover"] == 30.0

    await _create_transaction(
        integration_client,
        account_id,
        category_id,
        "2024-01-20",
        -10.0,
        "Backdated January spend",
    )

    rebuilt_march_cat = await _summary_for_category(
        integration_client, "2024-03-01", category_id
    )
    assert rebuilt_march_cat["totals"]["carryover"] == 20.0

    february_snapshot = await _test_session.scalar(
        select(BudgetCarryover).where(
            BudgetCarryover.category_id == category_id,
            BudgetCarryover.period_start == date(2024, 2, 1),
        )
    )
    assert february_snapshot is not None
    assert float(february_snapshot.accumulated) == 20.0


@pytest.mark.integration
async def test_copy_budget_preserves_snapshots_for_untouched_categories(
    integration_client, _test_session, account_id, category_id
):
    """Copy with overwrite=False must not invalidate categories whose
    target-month budget existed before the copy (they were skipped by
    the bulk-copy statement, so their downstream snapshots are still
    valid)."""
    await _enable_rollover(integration_client, category_id)
    for month_str in ("2024-01-01", "2024-02-01", "2024-03-01", "2024-04-01"):
        await _create_budget(integration_client, month_str, 100.0, category_id)
    await _create_transaction(
        integration_client,
        account_id,
        category_id,
        "2024-01-05",
        -10.0,
        "January spend",
    )

    await _summary_for_category(integration_client, "2024-05-01", category_id)
    snapshots_before = await _test_session.scalar(
        select(func.count()).select_from(BudgetCarryover)
    )
    assert snapshots_before == 4

    resp = await integration_client.post(
        "/budgets/copy",
        json={
            "source_month": "2024-02-01",
            "target_month": "2024-04-01",
            "overwrite": False,
        },
    )
    assert resp.status_code == 200

    april_snapshot = await _test_session.scalar(
        select(BudgetCarryover).where(
            BudgetCarryover.category_id == category_id,
            BudgetCarryover.period_start == date(2024, 4, 1),
        )
    )
    assert april_snapshot is not None


@pytest.mark.integration
async def test_stale_snapshots_before_rollover_start_are_purged_on_rebuild(
    integration_client, _test_session, account_id, category_id, tenant_id
):
    """Snapshots older than the current rollover_start_month are
    discarded on the next rebuild. Protects against latent rows
    left over from historical state or partial invalidation."""
    await _enable_rollover(integration_client, category_id)
    resp = await integration_client.put(
        f"/categories/{category_id}",
        json={"rollover_start_month": "2024-03-01"},
    )
    assert resp.status_code == 200

    stale = BudgetCarryover(
        tenant_id=tenant_id,
        category_id=category_id,
        period_start=date(2024, 1, 1),
        accumulated=999.0,
    )
    _test_session.add(stale)
    await _test_session.flush()

    await _create_budget(integration_client, "2024-03-01", 100.0, category_id)
    await _summary_for_category(integration_client, "2024-04-01", category_id)

    stale_row = await _test_session.scalar(
        select(BudgetCarryover).where(
            BudgetCarryover.category_id == category_id,
            BudgetCarryover.period_start == date(2024, 1, 1),
        )
    )
    assert stale_row is None

    march_row = await _test_session.scalar(
        select(BudgetCarryover).where(
            BudgetCarryover.category_id == category_id,
            BudgetCarryover.period_start == date(2024, 3, 1),
        )
    )
    assert march_row is not None


@pytest.mark.integration
async def test_budget_period_settings_change_clears_carryover_snapshots(
    integration_client, _test_session, account_id, category_id
):
    await _enable_rollover(integration_client, category_id)
    await _create_budget(integration_client, "2024-01-01", 100.0, category_id)
    await _create_transaction(
        integration_client,
        account_id,
        category_id,
        "2024-01-05",
        -20.0,
        "January spend",
    )

    await _summary_for_category(integration_client, "2024-02-01", category_id)
    snapshot_count = await _test_session.scalar(
        select(func.count()).select_from(BudgetCarryover)
    )
    assert snapshot_count == 1

    resp = await integration_client.patch(
        "/auth/settings",
        json={
            "budget_period_type": "days",
            "budget_period_anchor": "2024-01-01T00:00:00Z",
            "budget_period_interval": 7,
        },
    )
    assert resp.status_code == 200

    snapshot_count_after = await _test_session.scalar(
        select(func.count()).select_from(BudgetCarryover)
    )
    assert snapshot_count_after == 0
