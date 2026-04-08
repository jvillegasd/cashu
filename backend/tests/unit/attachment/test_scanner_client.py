"""Tests for the httpx-based MalwareScannerClient.

The client is now enqueue-only: it POSTs a file to ``/scan`` and returns
the scanner's ``job_id``. Transport failures surface as
:class:`ScannerEnqueueError` so the upload service can flip the row to
``scan_status='error'`` without hiding the cause.
"""

import httpx
import pytest
from src.attachment.clients.scanner import (
    MalwareScannerClient,
    ScannerEnqueueError,
)


@pytest.fixture()
def scanner() -> MalwareScannerClient:
    return MalwareScannerClient()


def _attach_mock_transport(
    scanner: MalwareScannerClient, handler: httpx.MockTransport
) -> None:
    """Replace the scanner's AsyncClient with one backed by a mock transport."""
    scanner._client = httpx.AsyncClient(
        base_url="http://scanner.test",
        transport=handler,
        headers={"X-API-Key": scanner._settings.MALWARE_SCANNER_API_KEY},
    )


async def test_enqueue_scan_returns_job_id(scanner: MalwareScannerClient) -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/scan"
        assert request.headers["x-api-key"]
        captured["body"] = request.content
        return httpx.Response(202, json={"job_id": "abc123", "status": "queued"})

    _attach_mock_transport(scanner, httpx.MockTransport(handler))
    try:
        enqueued = await scanner.enqueue_scan(
            file_bytes=b"hello",
            filename="a.txt",
            mime_type="text/plain",
            callback_url="http://backend/webhooks/malware-scan",
        )
    finally:
        await scanner.close()

    assert enqueued.job_id == "abc123"
    assert b"callback_url" in captured["body"]  # type: ignore[operator]


async def test_enqueue_scan_raises_on_http_error(
    scanner: MalwareScannerClient,
) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"detail": "clamd down"})

    _attach_mock_transport(scanner, httpx.MockTransport(handler))
    try:
        with pytest.raises(ScannerEnqueueError):
            await scanner.enqueue_scan(
                file_bytes=b"hi",
                filename="a.txt",
                mime_type="text/plain",
                callback_url="http://backend/webhooks/malware-scan",
            )
    finally:
        await scanner.close()


async def test_enqueue_scan_raises_on_transport_error(
    scanner: MalwareScannerClient,
) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom")

    _attach_mock_transport(scanner, httpx.MockTransport(handler))
    try:
        with pytest.raises(ScannerEnqueueError):
            await scanner.enqueue_scan(
                file_bytes=b"hi",
                filename="a.txt",
                mime_type="text/plain",
                callback_url="http://backend/webhooks/malware-scan",
            )
    finally:
        await scanner.close()


async def test_enqueue_scan_raises_on_bad_body(
    scanner: MalwareScannerClient,
) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(202, json={"status": "queued"})  # no job_id

    _attach_mock_transport(scanner, httpx.MockTransport(handler))
    try:
        with pytest.raises(ScannerEnqueueError):
            await scanner.enqueue_scan(
                file_bytes=b"hi",
                filename="a.txt",
                mime_type="text/plain",
                callback_url="http://backend/webhooks/malware-scan",
            )
    finally:
        await scanner.close()


async def test_health_true_on_200(scanner: MalwareScannerClient) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"clamd_reachable": True, "redis_reachable": True}
        )

    _attach_mock_transport(scanner, httpx.MockTransport(handler))
    try:
        assert await scanner.health() is True
    finally:
        await scanner.close()


async def test_health_false_on_transport_error(
    scanner: MalwareScannerClient,
) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom")

    _attach_mock_transport(scanner, httpx.MockTransport(handler))
    try:
        assert await scanner.health() is False
    finally:
        await scanner.close()
