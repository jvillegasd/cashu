"""Tests for the httpx-based MalwareScannerClient."""

import httpx
import pytest
from src.attachment.clients.scanner import MalwareScannerClient


@pytest.fixture()
def scanner() -> MalwareScannerClient:
    return MalwareScannerClient()


async def test_scan_returns_clean(scanner: MalwareScannerClient) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/scan"
        return httpx.Response(
            200,
            json={
                "status": "clean",
                "threat_name": None,
                "scanned_at": "2026-04-07T00:00:00+00:00",
            },
        )

    scanner._client = httpx.AsyncClient(
        base_url="http://scanner.test", transport=httpx.MockTransport(handler)
    )
    try:
        result = await scanner.scan(b"hello", "a.txt", "text/plain")
    finally:
        await scanner.close()

    assert result.status == "clean"
    assert result.threat_name is None


async def test_scan_returns_infected(scanner: MalwareScannerClient) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "status": "infected",
                "threat_name": "Eicar-Test-Signature",
                "scanned_at": "2026-04-07T00:00:00+00:00",
            },
        )

    scanner._client = httpx.AsyncClient(
        base_url="http://scanner.test", transport=httpx.MockTransport(handler)
    )
    try:
        result = await scanner.scan(b"bad", "bad.txt", "text/plain")
    finally:
        await scanner.close()

    assert result.status == "infected"
    assert result.threat_name == "Eicar-Test-Signature"


async def test_scan_transport_error_returns_error_result(
    scanner: MalwareScannerClient,
) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom")

    scanner._client = httpx.AsyncClient(
        base_url="http://scanner.test", transport=httpx.MockTransport(handler)
    )
    try:
        result = await scanner.scan(b"hi", "a.txt", "text/plain")
    finally:
        await scanner.close()

    assert result.status == "error"
    assert result.threat_name is None


async def test_health_true_on_200(scanner: MalwareScannerClient) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"clamd_reachable": True})

    scanner._client = httpx.AsyncClient(
        base_url="http://scanner.test", transport=httpx.MockTransport(handler)
    )
    try:
        assert await scanner.health() is True
    finally:
        await scanner.close()


async def test_health_false_on_transport_error(
    scanner: MalwareScannerClient,
) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom")

    scanner._client = httpx.AsyncClient(
        base_url="http://scanner.test", transport=httpx.MockTransport(handler)
    )
    try:
        assert await scanner.health() is False
    finally:
        await scanner.close()
