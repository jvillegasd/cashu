"""Transaction domain business logic."""

import codecs
import csv
import io
import re
from datetime import date, datetime
from typing import Optional

from src.account.exceptions import AccountClosed
from src.account.service import recalculate_balance
from src.budget_allocation.service import (
    get_user_period_config,
    invalidate_carryover_from_period,
)
from src.exchange_rate.service import get_source_rate_info
from src.interfaces import IUnitOfWork
from src.pagination import PaginationParams
from src.recurrent.service import create_payment, delete_payment_by_transaction
from src.transaction.exceptions import InvalidCSVFormat, InvalidEncoding
from src.transaction.models import Transaction
from src.transaction.schemas import TransactionCreateIn, TransactionUpdateIn


async def attach_exchange_rate(transaction: Transaction, uow: IUnitOfWork) -> None:
    """Store the EUR-based source rate on a transaction.

    Always writes the rate for the transaction's currency on its date,
    regardless of the user's current primary currency. This keeps historical
    amounts convertible even if the user later switches primary currency.

    Writes ``None`` to both fields when no rate is available (e.g. currency
    not supported or date missing from exchange_rate table), which also
    clears stale values left over from a prior update.

    Only issues an UPDATE when the resolved values actually changed, to
    avoid unnecessary audit rows on no-op calls.
    """
    rate_info = await get_source_rate_info(transaction.currency, transaction.date, uow)
    if rate_info is None:
        new_id: int | None = None
        new_value: float | None = None
    else:
        eur_rate, er_id = rate_info
        new_id = er_id
        new_value = float(eur_rate)

    if (
        transaction.exchange_rate_id == new_id
        and transaction.exchange_rate_value == new_value
    ):
        return

    await uow.transactions.update_by_id(
        transaction.id,
        exchange_rate_id=new_id,
        exchange_rate_value=new_value,
    )


# Mapping of recognized CSV column names to internal field names
_HEADER_ALIASES: dict[str, str] = {
    "date": "date",
    "payee": "payee",
    "description": "payee",
    "merchant": "payee",
    "amount": "amount",
    "currency": "currency",
    "category": "category",
    "notes": "notes",
    "memo": "notes",
    "note": "notes",
}

_REQUIRED_FIELDS = {"date", "payee", "amount"}

_DATE_FORMATS = [
    "%Y-%m-%d",
    "%m/%d/%Y",
    "%d/%m/%Y",
    "%Y/%m/%d",
    "%m-%d-%Y",
    "%d-%m-%Y",
]


def _parse_date(value: str) -> date:
    """Parse a date string trying multiple formats."""
    value = value.strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unrecognized date format: {value}")


def _parse_amount(value: str) -> float:
    """Parse an amount string, stripping currency symbols and thousand separators."""
    value = value.strip()
    # Remove currency symbols and whitespace
    value = re.sub(r"[^\d.,\-+]", "", value)
    # Handle European format: 1.234,56 → 1234.56
    if "," in value and "." in value:
        if value.rindex(",") > value.rindex("."):
            value = value.replace(".", "").replace(",", ".")
        else:
            value = value.replace(",", "")
    elif "," in value:
        # Could be decimal separator (1234,56) or thousand sep (1,234)
        parts = value.split(",")
        if len(parts[-1]) == 2:
            value = value.replace(",", ".")
        else:
            value = value.replace(",", "")
    return float(value)


def _normalize_headers(
    raw_headers: list[str],
) -> dict[str, str]:
    """Map raw CSV headers to internal field names. Returns {column_index_name: field}."""
    mapping: dict[str, str] = {}
    for header in raw_headers:
        normalized = header.strip().lower()
        if normalized in _HEADER_ALIASES:
            mapping[header] = _HEADER_ALIASES[normalized]
    return mapping


async def import_transactions_from_csv(
    file_content: bytes,
    account_id: int,
    delimiter: str,
    currency_override: Optional[str],
    encoding: str,
    uow: IUnitOfWork,
    user_id: int | None = None,
) -> dict:
    """Parse a CSV file and bulk-create transactions.

    Returns a dict with keys: imported, skipped, errors.
    """
    # Validate encoding
    try:
        codecs.lookup(encoding)
    except LookupError:
        raise InvalidEncoding(encoding)

    # Decode file content
    try:
        text = file_content.decode(encoding)
    except (UnicodeDecodeError, LookupError):
        raise InvalidEncoding(encoding)

    # Validate account exists and is open
    account = await uow.accounts.get_by_id(account_id)
    if account.status == "closed":
        raise AccountClosed()

    # Parse CSV
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    if reader.fieldnames is None:
        raise InvalidCSVFormat("CSV file is empty or has no headers")

    header_mapping = _normalize_headers(list(reader.fieldnames))
    mapped_fields = set(header_mapping.values())

    # Check required fields
    missing = _REQUIRED_FIELDS - mapped_fields
    if missing:
        raise InvalidCSVFormat(
            f"Missing required columns: {', '.join(sorted(missing))}. "
            f"Required: date, payee (or description/merchant), amount"
        )

    # Pre-load categories for name lookup
    category_result = await uow.categories.find_all(
        pagination=PaginationParams(page=-1)
    )
    category_map: dict[str, int] = {
        cat.name.lower(): cat.id for cat in category_result.items
    }

    valid_rows: list[dict] = []
    errors: list[dict] = []

    for row_num, row in enumerate(reader, start=2):  # start=2 because row 1 is header
        try:
            # Build a mapped row
            mapped: dict[str, str] = {}
            for csv_col, field_name in header_mapping.items():
                val = row.get(csv_col, "")
                if val and field_name not in mapped:
                    mapped[field_name] = val.strip()

            # Validate required fields have values
            for field in _REQUIRED_FIELDS:
                if not mapped.get(field):
                    raise ValueError(f"Missing required value: {field}")

            parsed_date = _parse_date(mapped["date"])
            parsed_amount = _parse_amount(mapped["amount"])

            # Resolve currency
            if currency_override:
                currency = currency_override.upper()
            elif mapped.get("currency"):
                currency = mapped["currency"].upper()[:3]
            else:
                currency = "USD"

            # Resolve category
            category_id: Optional[int] = None
            if mapped.get("category"):
                category_id = category_map.get(mapped["category"].lower())

            notes = mapped.get("notes", "")

            valid_rows.append(
                {
                    "date": parsed_date,
                    "payee": mapped["payee"][:255],
                    "amount": parsed_amount,
                    "currency": currency,
                    "notes": notes[:1000],
                    "account_id": account_id,
                    "category_id": category_id,
                }
            )
        except (ValueError, KeyError) as exc:
            errors.append({"row": row_num, "reason": str(exc)})

    # Insert transactions and attach exchange rates per row
    if valid_rows:
        affected_periods: dict[int, date] = {}
        for row in valid_rows:
            tx = await uow.transactions.create(**row)
            await attach_exchange_rate(tx, uow)
            category_id = row.get("category_id")
            tx_date = row.get("date")
            if isinstance(category_id, int) and isinstance(tx_date, date):
                existing = affected_periods.get(category_id)
                if existing is None or tx_date < existing:
                    affected_periods[category_id] = tx_date

        # Recalculate account balance
        await recalculate_balance(account_id, uow)

        if affected_periods and user_id is not None:
            period_type, anchor, interval = await get_user_period_config(uow, user_id)
            for category_id, affected_date in affected_periods.items():
                await invalidate_carryover_from_period(
                    uow,
                    category_id,
                    affected_date,
                    period_type=period_type,
                    anchor=anchor,
                    interval=interval,
                )

    return {
        "imported": len(valid_rows),
        "skipped": len(errors),
        "errors": errors,
    }


async def create_transaction(
    data: TransactionCreateIn, uow: IUnitOfWork, user_id: int
) -> Transaction:
    """Create a transaction and invalidate rollover snapshots if needed."""
    account = await uow.accounts.get_by_id(data.account_id)
    if account.status == "closed":
        raise AccountClosed()

    transaction = await uow.transactions.create(**data.model_dump())
    await attach_exchange_rate(transaction, uow)

    if transaction.recurrent_id:
        recurrent = await uow.recurrent_transactions.get_by_id(transaction.recurrent_id)
        await create_payment(
            recurrent_id=transaction.recurrent_id,
            transaction_id=transaction.id,
            transaction_date=transaction.date,
            cadence=recurrent.cadence,
            uow=uow,
        )

    await recalculate_balance(data.account_id, uow)

    if transaction.category_id is not None:
        period_type, anchor, interval = await get_user_period_config(uow, user_id)
        await invalidate_carryover_from_period(
            uow,
            transaction.category_id,
            transaction.date,
            period_type=period_type,
            anchor=anchor,
            interval=interval,
        )

    return transaction


async def update_transaction(
    transaction_id: int, data: TransactionUpdateIn, uow: IUnitOfWork, user_id: int
) -> Transaction:
    """Update a transaction and invalidate affected rollover snapshots."""
    old = await uow.transactions.get_by_id(transaction_id)
    old_recurrent_id = old.recurrent_id
    old_account_id = old.account_id
    old_currency = old.currency
    old_date = old.date
    old_category_id = old.category_id

    update_data = data.model_dump(exclude_unset=True)
    new_account_id = update_data.get("account_id")
    if new_account_id and new_account_id != old_account_id:
        new_account = await uow.accounts.get_by_id(new_account_id)
        if new_account.status == "closed":
            raise AccountClosed()

    transaction = await uow.transactions.update_by_id(transaction_id, **update_data)

    currency_changed = transaction.currency != old_currency
    date_changed = transaction.date != old_date
    if currency_changed or date_changed:
        await attach_exchange_rate(transaction, uow)
    new_recurrent_id = transaction.recurrent_id

    if old_recurrent_id != new_recurrent_id:
        if old_recurrent_id:
            await delete_payment_by_transaction(transaction.id, uow)
        if new_recurrent_id:
            recurrent = await uow.recurrent_transactions.get_by_id(new_recurrent_id)
            await create_payment(
                recurrent_id=new_recurrent_id,
                transaction_id=transaction.id,
                transaction_date=transaction.date,
                cadence=recurrent.cadence,
                uow=uow,
            )

    await recalculate_balance(transaction.account_id, uow)
    if old_account_id != transaction.account_id:
        await recalculate_balance(old_account_id, uow)

    affected_categories = {
        category_id
        for category_id in (old_category_id, transaction.category_id)
        if category_id is not None
    }
    if affected_categories:
        period_type, anchor, interval = await get_user_period_config(uow, user_id)
        earliest_date = min(old_date, transaction.date)
        for category_id in affected_categories:
            await invalidate_carryover_from_period(
                uow,
                category_id,
                earliest_date,
                period_type=period_type,
                anchor=anchor,
                interval=interval,
            )

    return transaction


async def delete_transaction(
    transaction_id: int, uow: IUnitOfWork, user_id: int
) -> Transaction:
    """Delete a transaction and invalidate affected rollover snapshots."""
    transaction = await uow.transactions.get_by_id(transaction_id)
    if transaction.recurrent_id:
        await delete_payment_by_transaction(transaction.id, uow)
    await uow.transactions.delete_by_id(transaction_id)

    await recalculate_balance(transaction.account_id, uow)

    if transaction.category_id is not None:
        period_type, anchor, interval = await get_user_period_config(uow, user_id)
        await invalidate_carryover_from_period(
            uow,
            transaction.category_id,
            transaction.date,
            period_type=period_type,
            anchor=anchor,
            interval=interval,
        )

    return transaction
