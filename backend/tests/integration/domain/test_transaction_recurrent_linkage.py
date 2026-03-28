"""Integration tests for transaction-recurrent payment linkage."""

import pytest


@pytest.mark.integration
async def test_create_transaction_with_recurrent_creates_payment(
    integration_client,
    dashboard_test_data,
    account_id,
    category_id,
    expense_recurrent_id,
):
    """Creating a transaction with recurrent_id marks the cycle as paid."""
    resp = await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-15",
            "payee": "Netflix Payment",
            "amount": -15.99,
            "account_id": account_id,
            "category_id": category_id,
            "recurrent_id": expense_recurrent_id,
        },
    )
    assert resp.status_code == 201
    txn_id = resp.json()["id"]

    resp = await integration_client.get("/recurrent-transactions?cycle_date=2024-03-01")
    assert resp.status_code == 200
    items = resp.json()["items"]
    recurrent = next(r for r in items if r["id"] == expense_recurrent_id)
    paid_cycles = [c for c in recurrent["cycles"] if c["is_paid"]]
    assert len(paid_cycles) >= 1
    assert any(c["transaction_id"] == txn_id for c in paid_cycles)


@pytest.mark.integration
async def test_update_transaction_add_recurrent_id(
    integration_client, dashboard_test_data, account_id, expense_recurrent_id
):
    """Adding recurrent_id to an existing transaction creates a payment."""
    create_resp = await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-10",
            "payee": "Unlinked Payment",
            "amount": -50.00,
            "account_id": account_id,
        },
    )
    txn_id = create_resp.json()["id"]

    resp = await integration_client.put(
        f"/transactions/{txn_id}",
        json={"recurrent_id": expense_recurrent_id},
    )
    assert resp.status_code == 200

    resp = await integration_client.get("/recurrent-transactions?cycle_date=2024-03-01")
    items = resp.json()["items"]
    recurrent = next(r for r in items if r["id"] == expense_recurrent_id)
    paid = [c for c in recurrent["cycles"] if c.get("transaction_id") == txn_id]
    assert len(paid) >= 1


@pytest.mark.integration
async def test_update_transaction_remove_recurrent_id(
    integration_client, dashboard_test_data, account_id, expense_recurrent_id
):
    """Removing recurrent_id from a transaction deletes the payment."""
    create_resp = await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-10",
            "payee": "To Unlink",
            "amount": -30.00,
            "account_id": account_id,
            "recurrent_id": expense_recurrent_id,
        },
    )
    txn_id = create_resp.json()["id"]

    resp = await integration_client.put(
        f"/transactions/{txn_id}",
        json={"recurrent_id": None},
    )
    assert resp.status_code == 200

    resp = await integration_client.get("/recurrent-transactions?cycle_date=2024-03-01")
    items = resp.json()["items"]
    recurrent = next((r for r in items if r["id"] == expense_recurrent_id), None)
    if recurrent:
        paid = [c for c in recurrent["cycles"] if c.get("transaction_id") == txn_id]
        assert len(paid) == 0


@pytest.mark.integration
async def test_update_transaction_change_recurrent_id(
    integration_client,
    dashboard_test_data,
    account_id,
    expense_recurrent_id,
    income_recurrent_id,
):
    """Changing recurrent_id deletes old payment and creates new."""
    create_resp = await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-15",
            "payee": "Switchable Payment",
            "amount": -15.99,
            "account_id": account_id,
            "recurrent_id": expense_recurrent_id,
        },
    )
    txn_id = create_resp.json()["id"]

    resp = await integration_client.put(
        f"/transactions/{txn_id}",
        json={"recurrent_id": income_recurrent_id},
    )
    assert resp.status_code == 200

    resp = await integration_client.get("/recurrent-transactions?cycle_date=2024-03-01")
    items = resp.json()["items"]

    old_rec = next((r for r in items if r["id"] == expense_recurrent_id), None)
    if old_rec:
        old_paid = [c for c in old_rec["cycles"] if c.get("transaction_id") == txn_id]
        assert len(old_paid) == 0

    new_rec = next(r for r in items if r["id"] == income_recurrent_id)
    new_paid = [c for c in new_rec["cycles"] if c.get("transaction_id") == txn_id]
    assert len(new_paid) >= 1


@pytest.mark.integration
async def test_delete_transaction_with_recurrent_deletes_payment(
    integration_client, dashboard_test_data, account_id, expense_recurrent_id
):
    """Deleting a linked transaction removes the payment."""
    create_resp = await integration_client.post(
        "/transactions",
        json={
            "date": "2024-03-20",
            "payee": "To Delete",
            "amount": -25.00,
            "account_id": account_id,
            "recurrent_id": expense_recurrent_id,
        },
    )
    txn_id = create_resp.json()["id"]

    resp = await integration_client.delete(f"/transactions/{txn_id}")
    assert resp.status_code == 204

    resp = await integration_client.get("/recurrent-transactions?cycle_date=2024-03-01")
    items = resp.json()["items"]
    recurrent = next((r for r in items if r["id"] == expense_recurrent_id), None)
    if recurrent:
        paid = [c for c in recurrent["cycles"] if c.get("transaction_id") == txn_id]
        assert len(paid) == 0
