"""Integration tests for POST /transactions/import endpoint."""

import pytest


@pytest.mark.integration
async def test_import_csv_success(integration_client, account_id, category_id):
    """Import a valid CSV and verify transactions are created."""
    csv_content = "date,payee,amount,category\n2024-03-15,Grocery Store,-85.50,Rent\n"

    resp = await integration_client.post(
        "/transactions/import",
        data={"account_id": str(account_id), "delimiter": ",", "encoding": "utf-8"},
        files={"file": ("test.csv", csv_content.encode(), "text/csv")},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["imported"] == 1
    assert body["skipped"] == 0

    # Verify transaction was actually created
    list_resp = await integration_client.get("/transactions")
    assert list_resp.status_code == 200
    items = list_resp.json()["items"]
    payees = [t["payee"] for t in items]
    assert "Grocery Store" in payees


@pytest.mark.integration
async def test_import_csv_with_currency_override(integration_client, account_id):
    """Currency override should apply to all imported rows."""
    csv_content = "date,payee,amount\n2024-03-15,Store,-50.00\n"

    resp = await integration_client.post(
        "/transactions/import",
        data={
            "account_id": str(account_id),
            "delimiter": ",",
            "encoding": "utf-8",
            "currency_override": "EUR",
        },
        files={"file": ("test.csv", csv_content.encode(), "text/csv")},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["imported"] == 1

    # Verify currency
    list_resp = await integration_client.get("/transactions")
    items = list_resp.json()["items"]
    imported = [t for t in items if t["payee"] == "Store"]
    assert imported[0]["currency"] == "EUR"


@pytest.mark.integration
async def test_import_csv_missing_columns(integration_client, account_id):
    """CSV missing required columns should return 400."""
    csv_content = "date,notes\n2024-03-15,some note\n"

    resp = await integration_client.post(
        "/transactions/import",
        data={"account_id": str(account_id), "delimiter": ",", "encoding": "utf-8"},
        files={"file": ("test.csv", csv_content.encode(), "text/csv")},
    )

    assert resp.status_code == 400
    assert "Missing required columns" in resp.json()["detail"]


@pytest.mark.integration
async def test_import_csv_invalid_delimiter(integration_client, account_id):
    """Delimiter longer than 1 character should return 400."""
    csv_content = "date,payee,amount\n2024-03-15,Store,-50\n"

    resp = await integration_client.post(
        "/transactions/import",
        data={"account_id": str(account_id), "delimiter": ",,", "encoding": "utf-8"},
        files={"file": ("test.csv", csv_content.encode(), "text/csv")},
    )

    assert resp.status_code == 400


@pytest.mark.integration
async def test_import_csv_partial_rows(integration_client, account_id):
    """Mix of valid and invalid rows should import valid ones and report errors."""
    csv_content = (
        "date,payee,amount\n"
        "2024-03-15,Good Row,-50.00\n"
        "not-a-date,Bad Row,abc\n"
        "2024-03-16,Also Good,-25.00\n"
    )

    resp = await integration_client.post(
        "/transactions/import",
        data={"account_id": str(account_id), "delimiter": ",", "encoding": "utf-8"},
        files={"file": ("test.csv", csv_content.encode(), "text/csv")},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["imported"] == 2
    assert body["skipped"] == 1
    assert body["errors"][0]["row"] == 3
