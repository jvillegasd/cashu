"""Tests for the async FrankfurterClient."""

from datetime import date
from decimal import Decimal

import httpx
import pytest
from src.exchange_rate.client import (
    FrankfurterClient,
    _parse_v1_rates_map,
    _parse_v2_rates_response,
)
from src.settings import settings


def _attach_mock_transport(
    client: FrankfurterClient, handler: httpx.MockTransport
) -> None:
    """Swap the client's AsyncClient for one backed by a mock transport."""
    client._client = httpx.AsyncClient(
        base_url="https://api.frankfurter.dev",
        transport=handler,
    )


# ── Parser unit tests ─────────────────────────────────────────


class TestParseV1RatesMap:
    def test_injects_eur_base(self) -> None:
        rates = _parse_v1_rates_map({"USD": 1.1711, "GBP": 0.87105})
        assert rates["EUR"] == Decimal("1.0")
        assert rates["USD"] == Decimal("1.1711")
        assert rates["GBP"] == Decimal("0.87105")

    def test_empty_input_yields_only_eur(self) -> None:
        rates = _parse_v1_rates_map({})
        assert rates == {"EUR": Decimal("1.0")}


class TestParseV2RatesResponse:
    def test_single_date_extracts_max(self) -> None:
        response = [
            {"date": "2026-04-10", "base": "EUR", "quote": "USD", "rate": 1.1693},
            {"date": "2026-04-10", "base": "EUR", "quote": "COP", "rate": 4272.14},
        ]
        effective_date, rates = _parse_v2_rates_response(response)
        assert effective_date == date(2026, 4, 10)
        assert rates["EUR"] == Decimal("1.0")
        assert rates["USD"] == Decimal("1.1693")
        assert rates["COP"] == Decimal("4272.14")

    def test_mixed_dates_promotes_to_most_recent(self) -> None:
        response = [
            {"date": "2026-04-10", "base": "EUR", "quote": "USD", "rate": 1.1693},
            {"date": "2026-04-11", "base": "EUR", "quote": "AED", "rate": 4.2924},
            {"date": "2026-04-10", "base": "EUR", "quote": "COP", "rate": 4272.14},
        ]
        effective_date, rates = _parse_v2_rates_response(response)
        assert effective_date == date(2026, 4, 11)
        # All currencies are still present under the most-recent date
        assert rates["USD"] == Decimal("1.1693")
        assert rates["AED"] == Decimal("4.2924")
        assert rates["COP"] == Decimal("4272.14")

    def test_empty_response_raises(self) -> None:
        with pytest.raises(ValueError, match="empty list"):
            _parse_v2_rates_response([])


# ── fetch_latest routing via settings ─────────────────────────


async def test_fetch_latest_uses_v2_by_default(monkeypatch) -> None:
    monkeypatch.setattr(settings, "FRANKFURTER_API_VERSION", "v2")
    captured_path: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured_path["path"] = request.url.path
        captured_path["base_param"] = request.url.params.get("base", "")
        body = [
            {"date": "2026-04-10", "base": "EUR", "quote": "USD", "rate": 1.1693},
            {"date": "2026-04-10", "base": "EUR", "quote": "COP", "rate": 4272.14},
        ]
        return httpx.Response(200, json=body)

    client = FrankfurterClient()
    _attach_mock_transport(client, httpx.MockTransport(handler))
    try:
        rate_date, rates = await client.fetch_latest()
    finally:
        await client.close()

    assert captured_path["path"] == "/v2/rates"
    assert captured_path["base_param"] == "EUR"
    assert rate_date == date(2026, 4, 10)
    assert rates["COP"] == Decimal("4272.14")


async def test_fetch_latest_falls_back_to_v1_when_configured(monkeypatch) -> None:
    monkeypatch.setattr(settings, "FRANKFURTER_API_VERSION", "v1")
    captured_path: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured_path["path"] = request.url.path
        captured_path["from_param"] = request.url.params.get("from", "")
        return httpx.Response(
            200,
            json={
                "amount": 1.0,
                "base": "EUR",
                "date": "2026-04-11",
                "rates": {"USD": 1.1711, "GBP": 0.87105},
            },
        )

    client = FrankfurterClient()
    _attach_mock_transport(client, httpx.MockTransport(handler))
    try:
        rate_date, rates = await client.fetch_latest()
    finally:
        await client.close()

    assert captured_path["path"] == "/v1/latest"
    assert captured_path["from_param"] == "EUR"
    assert rate_date == date(2026, 4, 11)
    assert rates["USD"] == Decimal("1.1711")
    # v1 only exposes 30 currencies — COP is absent
    assert "COP" not in rates


async def test_fetch_for_date_v2(monkeypatch) -> None:
    monkeypatch.setattr(settings, "FRANKFURTER_API_VERSION", "v2")
    captured_path: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured_path["path"] = request.url.path
        body = [
            {"date": "2026-04-10", "base": "EUR", "quote": "USD", "rate": 1.1693},
        ]
        return httpx.Response(200, json=body)

    client = FrankfurterClient()
    _attach_mock_transport(client, httpx.MockTransport(handler))
    try:
        rates = await client.fetch_for_date(date(2026, 4, 10))
    finally:
        await client.close()

    assert captured_path["path"] == "/v2/rates/2026-04-10"
    assert rates["USD"] == Decimal("1.1693")


async def test_fetch_for_date_v2_returns_empty_on_404(monkeypatch) -> None:
    monkeypatch.setattr(settings, "FRANKFURTER_API_VERSION", "v2")

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"detail": "no data"})

    client = FrankfurterClient()
    _attach_mock_transport(client, httpx.MockTransport(handler))
    try:
        rates = await client.fetch_for_date(date(2026, 4, 5))
    finally:
        await client.close()

    assert rates == {}
