"""Exchange rate scheduled jobs."""

import logging
from datetime import date, timedelta
from decimal import Decimal

from src.exchange_rate.client import FrankfurterClient
from src.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


async def run_daily_rate_fetch() -> None:
    """Fetch the latest exchange rates and fill any date gaps.

    Called daily by APScheduler at 14:30 UTC (after ECB publishes ~16:00 CET).
    Fills weekend/holiday gaps by copying the previous business day's rates
    forward, ensuring no date gaps exist for simple equi-join queries.
    """
    try:
        async with FrankfurterClient() as fx:
            rate_date, rates = await fx.fetch_latest()
        logger.info(
            "Fetched exchange rates for %s (%d currencies)", rate_date, len(rates)
        )

        async with UnitOfWork() as uow:
            # Fill any gaps between the last stored date and the freshly
            # fetched rate_date using the PRIOR business day's stored
            # rates. Copying rate_date's rates backwards would use a
            # future rate for Saturday/Sunday/holiday entries.
            latest_stored = await uow.exchange_rates.get_latest_date()
            if latest_stored and latest_stored < rate_date:
                prior_rates = await uow.exchange_rates.get_rates_for_date(latest_stored)
                if prior_rates:
                    await _fill_gaps(uow, latest_stored, rate_date, prior_rates)

            # Upsert today's rates
            await uow.exchange_rates.bulk_upsert(rate_date, rates)

            # Fill forward to today using the freshly fetched rates. This
            # is correct because rate_date is the most recent publication
            # and today has no newer data yet.
            today = date.today()
            if rate_date < today:
                current = rate_date + timedelta(days=1)
                while current <= today:
                    await uow.exchange_rates.bulk_upsert(current, rates)
                    current += timedelta(days=1)

    except Exception:
        logger.exception("Failed to fetch daily exchange rates")


async def _fill_gaps(
    uow: UnitOfWork,
    last_stored: date,
    new_date: date,
    fallback_rates: dict[str, Decimal],
) -> None:
    """Fill date gaps between last stored and new date with fallback rates."""
    current = last_stored + timedelta(days=1)
    while current < new_date:
        # Use fallback (most recent known rates) for gap days
        existing = await uow.exchange_rates.get_rates_for_date(current)
        if not existing:
            await uow.exchange_rates.bulk_upsert(current, fallback_rates)
        current += timedelta(days=1)
