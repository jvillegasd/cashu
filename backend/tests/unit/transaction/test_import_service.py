"""Unit tests for the CSV import service."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from src.transaction.exceptions import InvalidCSVFormat, InvalidEncoding
from src.transaction.service import (
    _parse_amount,
    _parse_date,
    import_transactions_from_csv,
)

# ── Date parsing ──────────────────────────────────────────────


class TestParseDate:
    def test_iso_format(self):
        assert _parse_date("2024-03-15").isoformat() == "2024-03-15"

    def test_us_format(self):
        assert _parse_date("03/15/2024").isoformat() == "2024-03-15"

    def test_eu_format(self):
        assert _parse_date("15/03/2024").isoformat() == "2024-03-15"

    def test_slash_ymd(self):
        assert _parse_date("2024/03/15").isoformat() == "2024-03-15"

    def test_invalid_raises(self):
        with pytest.raises(ValueError, match="Unrecognized date format"):
            _parse_date("not-a-date")


# ── Amount parsing ────────────────────────────────────────────


class TestParseAmount:
    def test_plain_number(self):
        assert _parse_amount("1234.56") == 1234.56

    def test_negative(self):
        assert _parse_amount("-99.50") == -99.50

    def test_currency_symbol(self):
        assert _parse_amount("$1,234.56") == 1234.56

    def test_euro_format(self):
        assert _parse_amount("1.234,56") == 1234.56

    def test_comma_decimal(self):
        assert _parse_amount("1234,56") == 1234.56

    def test_comma_thousands(self):
        assert _parse_amount("1,234") == 1234.0


# ── Full import service ───────────────────────────────────────


def _make_uow(account_status: str = "active", categories: list | None = None):
    """Build a mock UoW with accounts, categories, and transactions repos."""
    uow = AsyncMock()

    account = MagicMock()
    account.status = account_status
    uow.accounts.get_by_id.return_value = account

    cat_items = categories or []
    cat_result = MagicMock()
    cat_result.items = cat_items
    uow.categories.find_all.return_value = cat_result

    uow.transactions.create.return_value = MagicMock()

    # No exchange rate row → attach_exchange_rate becomes a no-op during import.
    uow.exchange_rates.get_rate_for_currency_date.return_value = None

    return uow


def _csv_bytes(lines: list[str], encoding: str = "utf-8") -> bytes:
    return "\n".join(lines).encode(encoding)


async def test_import_valid_csv():
    uow = _make_uow()
    content = _csv_bytes(
        [
            "date,payee,amount",
            "2024-03-01,Grocery Store,-85.50",
            "2024-03-02,Coffee Shop,-4.25",
        ]
    )

    result = await import_transactions_from_csv(
        file_content=content,
        account_id=1,
        delimiter=",",
        currency_override=None,
        encoding="utf-8",
        uow=uow,
    )

    assert result["imported"] == 2
    assert result["skipped"] == 0
    assert result["errors"] == []
    assert uow.transactions.create.call_count == 2
    row = uow.transactions.create.call_args_list[0].kwargs
    assert row["payee"] == "Grocery Store"
    assert row["amount"] == -85.50
    assert row["account_id"] == 1
    assert row["currency"] == "USD"


async def test_import_all_columns():
    cat = MagicMock()
    cat.name = "Food"
    cat.id = 10
    uow = _make_uow(categories=[cat])
    content = _csv_bytes(
        [
            "date,payee,amount,currency,category,notes",
            "2024-03-01,Store,-50.00,EUR,Food,Weekly groceries",
        ]
    )

    result = await import_transactions_from_csv(
        file_content=content,
        account_id=1,
        delimiter=",",
        currency_override=None,
        encoding="utf-8",
        uow=uow,
    )

    assert result["imported"] == 1
    row = uow.transactions.create.call_args_list[0].kwargs
    assert row["currency"] == "EUR"
    assert row["category_id"] == 10
    assert row["notes"] == "Weekly groceries"


async def test_import_currency_override():
    uow = _make_uow()
    content = _csv_bytes(
        [
            "date,payee,amount,currency",
            "2024-03-01,Store,-50.00,USD",
        ]
    )

    result = await import_transactions_from_csv(
        file_content=content,
        account_id=1,
        delimiter=",",
        currency_override="COP",
        encoding="utf-8",
        uow=uow,
    )

    assert result["imported"] == 1
    row = uow.transactions.create.call_args_list[0].kwargs
    assert row["currency"] == "COP"


async def test_import_category_not_found():
    uow = _make_uow(categories=[])
    content = _csv_bytes(
        [
            "date,payee,amount,category",
            "2024-03-01,Store,-50.00,NonExistent",
        ]
    )

    result = await import_transactions_from_csv(
        file_content=content,
        account_id=1,
        delimiter=",",
        currency_override=None,
        encoding="utf-8",
        uow=uow,
    )

    assert result["imported"] == 1
    row = uow.transactions.create.call_args_list[0].kwargs
    assert row["category_id"] is None


async def test_import_mixed_valid_invalid():
    uow = _make_uow()
    content = _csv_bytes(
        [
            "date,payee,amount",
            "2024-03-01,Store,-50.00",
            "not-a-date,Bad Row,abc",
            "2024-03-03,Coffee,-5.00",
        ]
    )

    result = await import_transactions_from_csv(
        file_content=content,
        account_id=1,
        delimiter=",",
        currency_override=None,
        encoding="utf-8",
        uow=uow,
    )

    assert result["imported"] == 2
    assert result["skipped"] == 1
    assert result["errors"][0]["row"] == 3


async def test_import_semicolon_delimiter():
    uow = _make_uow()
    content = _csv_bytes(
        [
            "date;payee;amount",
            "2024-03-01;Store;-50.00",
        ]
    )

    result = await import_transactions_from_csv(
        file_content=content,
        account_id=1,
        delimiter=";",
        currency_override=None,
        encoding="utf-8",
        uow=uow,
    )

    assert result["imported"] == 1


async def test_import_missing_required_columns():
    uow = _make_uow()
    content = _csv_bytes(["date,notes", "2024-03-01,some note"])

    with pytest.raises(InvalidCSVFormat, match="Missing required columns"):
        await import_transactions_from_csv(
            file_content=content,
            account_id=1,
            delimiter=",",
            currency_override=None,
            encoding="utf-8",
            uow=uow,
        )


async def test_import_empty_file():
    uow = _make_uow()
    content = b""

    with pytest.raises(InvalidCSVFormat, match="empty"):
        await import_transactions_from_csv(
            file_content=content,
            account_id=1,
            delimiter=",",
            currency_override=None,
            encoding="utf-8",
            uow=uow,
        )


async def test_import_headers_only():
    uow = _make_uow()
    content = _csv_bytes(["date,payee,amount"])

    result = await import_transactions_from_csv(
        file_content=content,
        account_id=1,
        delimiter=",",
        currency_override=None,
        encoding="utf-8",
        uow=uow,
    )

    assert result["imported"] == 0
    assert result["skipped"] == 0
    uow.transactions.create.assert_not_called()


async def test_import_invalid_encoding():
    uow = _make_uow()
    content = b"\xff\xfe"

    with pytest.raises(InvalidEncoding):
        await import_transactions_from_csv(
            file_content=content,
            account_id=1,
            delimiter=",",
            currency_override=None,
            encoding="utf-8",
            uow=uow,
        )


async def test_import_unknown_encoding():
    uow = _make_uow()
    content = b"date,payee,amount"

    with pytest.raises(InvalidEncoding):
        await import_transactions_from_csv(
            file_content=content,
            account_id=1,
            delimiter=",",
            currency_override=None,
            encoding="not-a-real-encoding",
            uow=uow,
        )


async def test_import_latin1_encoding():
    uow = _make_uow()
    content = _csv_bytes(
        [
            "date,payee,amount",
            "2024-03-01,Café,-5.00",
        ],
        encoding="latin-1",
    )

    result = await import_transactions_from_csv(
        file_content=content,
        account_id=1,
        delimiter=",",
        currency_override=None,
        encoding="latin-1",
        uow=uow,
    )

    assert result["imported"] == 1
    row = uow.transactions.create.call_args_list[0].kwargs
    assert row["payee"] == "Café"


async def test_import_closed_account():
    uow = _make_uow(account_status="closed")
    content = _csv_bytes(["date,payee,amount", "2024-03-01,Store,-50.00"])

    from src.account.exceptions import AccountClosed

    with pytest.raises(AccountClosed):
        await import_transactions_from_csv(
            file_content=content,
            account_id=1,
            delimiter=",",
            currency_override=None,
            encoding="utf-8",
            uow=uow,
        )


async def test_import_description_alias():
    """The 'description' column should map to 'payee'."""
    uow = _make_uow()
    content = _csv_bytes(
        [
            "date,description,amount",
            "2024-03-01,Coffee Shop,-5.00",
        ]
    )

    result = await import_transactions_from_csv(
        file_content=content,
        account_id=1,
        delimiter=",",
        currency_override=None,
        encoding="utf-8",
        uow=uow,
    )

    assert result["imported"] == 1
    row = uow.transactions.create.call_args_list[0].kwargs
    assert row["payee"] == "Coffee Shop"


async def test_import_memo_alias():
    """The 'memo' column should map to 'notes'."""
    uow = _make_uow()
    content = _csv_bytes(
        [
            "date,payee,amount,memo",
            "2024-03-01,Store,-50.00,Weekly shopping",
        ]
    )

    result = await import_transactions_from_csv(
        file_content=content,
        account_id=1,
        delimiter=",",
        currency_override=None,
        encoding="utf-8",
        uow=uow,
    )

    assert result["imported"] == 1
    row = uow.transactions.create.call_args_list[0].kwargs
    assert row["notes"] == "Weekly shopping"
