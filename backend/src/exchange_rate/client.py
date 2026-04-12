"""Frankfurter API client for fetching central-bank exchange rates."""

from __future__ import annotations

import logging
from datetime import date
from decimal import Decimal
from typing import Any

import httpx
from src.exchange_rate.constants import FRANKFURTER_BASE_URL
from src.settings import settings

logger = logging.getLogger(__name__)

TIMEOUT = 15.0


class FrankfurterClient:
    """Async httpx wrapper for the Frankfurter API (central-bank rates).

    All rates are returned relative to EUR (Frankfurter's base currency).
    EUR=1.0 is always injected since the API omits the base currency.

    The API version is read from ``settings.FRANKFURTER_API_VERSION`` and
    defaults to ``v2`` — which unlocks 164 fiat and commodity currencies
    sourced from 35 central banks (including Banco de la República for
    COP). Flip the setting to ``v1`` to fall back to the ECB-only feed
    (30 currencies) if the v2 beta ever regresses.

    The v1 and v2 response shapes differ:

    * ``v1`` returns ``{amount, base, date, rates: {USD: 1.17, ...}}`` —
      one date applies to all currencies.
    * ``v2`` returns a JSON list ``[{date, base, quote, rate}, ...]`` —
      each central bank publishes independently so currencies can carry
      different dates within one response.

    ``fetch_latest`` normalizes both shapes into ``(effective_date,
    {currency: rate})``. For v2, the effective date is the most recent
    ``date`` present in the response; currencies with older dates are
    still returned under that same date so the table holds one row per
    currency per day. This is acceptable because rates move slowly and
    the downstream aggregation queries use equi-joins on
    ``exchange_rate.date = transaction.date``.

    Usage::

        async with FrankfurterClient() as fx:
            rate_date, rates = await fx.fetch_latest()
    """

    def __init__(self, base_url: str = FRANKFURTER_BASE_URL) -> None:
        self._client = httpx.AsyncClient(
            base_url=base_url,
            timeout=TIMEOUT,
        )
        self._version = settings.FRANKFURTER_API_VERSION

    async def fetch_latest(self) -> tuple[date, dict[str, Decimal]]:
        """Fetch the most recent exchange rates.

        Returns ``(effective_date, {currency: rate})`` — rates are
        EUR-based, and EUR itself is always present with ``rate = 1.0``.
        """
        if self._version == "v2":
            response = await self._client.get("/v2/rates", params={"base": "EUR"})
            response.raise_for_status()
            return _parse_v2_rates_response(response.json())

        response = await self._client.get("/v1/latest", params={"from": "EUR"})
        response.raise_for_status()
        data = response.json()
        rate_date = date.fromisoformat(data["date"])
        rates = _parse_v1_rates_map(data["rates"])
        return rate_date, rates

    async def fetch_for_date(self, target_date: date) -> dict[str, Decimal]:
        """Fetch exchange rates for a specific date.

        Returns an empty dict if no rates are available (weekend or
        holiday before the scheduler has gap-filled).
        """
        if self._version == "v2":
            response = await self._client.get(
                f"/v2/rates/{target_date.isoformat()}",
                params={"base": "EUR"},
            )
            if response.status_code == 404:
                return {}
            response.raise_for_status()
            _, rates = _parse_v2_rates_response(response.json())
            return rates

        response = await self._client.get(
            f"/v1/{target_date.isoformat()}",
            params={"from": "EUR"},
        )
        if response.status_code == 404:
            return {}
        response.raise_for_status()
        data = response.json()
        return _parse_v1_rates_map(data["rates"])

    async def close(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> FrankfurterClient:
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.close()


def _parse_v1_rates_map(raw_rates: dict[str, float]) -> dict[str, Decimal]:
    """Convert v1's nested ``rates`` dict to Decimal and inject EUR=1.0."""
    rates: dict[str, Decimal] = {"EUR": Decimal("1.0")}
    for currency, value in raw_rates.items():
        rates[currency] = Decimal(str(value))
    return rates


def _parse_v2_rates_response(
    raw: list[dict[str, Any]],
) -> tuple[date, dict[str, Decimal]]:
    """Convert v2's list of per-currency rows to ``(date, rates_map)``.

    Picks the most recent ``date`` field from the response as the
    effective date, merges all quote/rate pairs into a single dict, and
    injects EUR=1.0.
    """
    rates: dict[str, Decimal] = {"EUR": Decimal("1.0")}
    effective_date: date | None = None
    for row in raw:
        row_date = date.fromisoformat(row["date"])
        if effective_date is None or row_date > effective_date:
            effective_date = row_date
        quote = row["quote"]
        rates[quote] = Decimal(str(row["rate"]))
    if effective_date is None:
        raise ValueError("Frankfurter v2 /rates returned an empty list")
    return effective_date, rates
