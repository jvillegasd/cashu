"""Exchange rate domain business logic."""

from datetime import date
from decimal import Decimal

from src.interfaces import IUnitOfWork


async def get_conversion_rate(
    from_currency: str,
    to_currency: str,
    on_date: date,
    uow: IUnitOfWork,
) -> tuple[float, int | None]:
    """Get the conversion rate from one currency to another on a given date.

    Returns (rate, exchange_rate_id) where:
    - rate: multiply amount by this to convert from_currency -> to_currency
    - exchange_rate_id: the ID of the source exchange_rate row (for FK storage)

    The exchange_rate_id points to the from_currency's rate row.
    """
    if from_currency == to_currency:
        return 1.0, None

    rates = await uow.exchange_rates.get_rates_for_date(on_date)
    if not rates:
        return 1.0, None

    source_rate = rates.get(from_currency)
    target_rate = rates.get(to_currency)

    if source_rate is None or target_rate is None:
        return 1.0, None

    conversion_rate = float(target_rate / source_rate)

    # Get the exchange_rate row ID for the source currency
    er_row = await uow.exchange_rates.get_rate_for_currency_date(from_currency, on_date)
    er_id = er_row.id if er_row else None

    return conversion_rate, er_id


async def get_source_rate_info(
    currency: str,
    on_date: date,
    uow: IUnitOfWork,
) -> tuple[Decimal, int] | None:
    """Get the EUR-based rate and row ID for a currency on a date.

    Used when storing rate info on a transaction at creation time.
    Returns (eur_rate, exchange_rate_id) or None if not found.
    """
    er_row = await uow.exchange_rates.get_rate_for_currency_date(currency, on_date)
    if er_row is None:
        return None
    return Decimal(str(er_row.rate)), er_row.id


async def convert_amount(
    amount: float,
    from_currency: str,
    to_currency: str,
    on_date: date,
    uow: IUnitOfWork,
) -> float:
    """Convert an amount from one currency to another using historical rates."""
    rate, _ = await get_conversion_rate(from_currency, to_currency, on_date, uow)
    return round(amount * rate, 4)


async def compute_converted_amount(
    amount: float,
    exchange_rate_value: float | None,
    primary_currency: str,
    transaction_date: date,
    uow: IUnitOfWork,
) -> float | None:
    """Compute the converted amount for a transaction.

    Uses the stored EUR-based rate on the transaction and looks up
    the primary currency's EUR-based rate for the transaction date.
    Returns None if conversion is not possible.
    """
    if exchange_rate_value is None:
        return None

    rates = await uow.exchange_rates.get_rates_for_date(transaction_date)
    primary_rate = rates.get(primary_currency)
    if primary_rate is None:
        return None

    return round(amount * float(primary_rate) / exchange_rate_value, 4)
