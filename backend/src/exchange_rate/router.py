"""Exchange rate domain API endpoints."""

from fastapi import APIRouter
from src.exchange_rate.constants import SUPPORTED_CURRENCIES
from src.exchange_rate.schemas import CurrencyOut, ExchangeRateOut, LatestRatesOut
from src.unit_of_work import UnitOfWorkDependency

router = APIRouter(tags=["Exchange Rates"])


@router.get("/currencies", response_model=list[CurrencyOut])
async def list_currencies() -> list[CurrencyOut]:
    """Return the curated list of supported currencies."""
    return [CurrencyOut(**c) for c in SUPPORTED_CURRENCIES]


@router.get("/exchange-rates/latest", response_model=LatestRatesOut)
async def get_latest_rates(uow: UnitOfWorkDependency) -> LatestRatesOut:
    """Return the most recent exchange rates."""
    latest_date = await uow.exchange_rates.get_latest_date()
    if latest_date is None:
        return LatestRatesOut(date=None, rates=[])  # type: ignore[arg-type]

    rates = await uow.exchange_rates.get_rates_for_date(latest_date)
    return LatestRatesOut(
        date=latest_date,
        rates=[
            ExchangeRateOut(currency=currency, rate=float(rate), date=latest_date)
            for currency, rate in sorted(rates.items())
        ],
    )
