"""Tests for the httpx-based MalwareScannerClient."""

import json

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


CALLER_JOB_ID = "a" * 32
MANIFEST_KWARGS: dict[str, object] = {
    "attachment_id": 42,
    "storage_bucket": "cashu-attachments",
    "storage_key": "10/1/abc.pdf",
    "file_size": 12345,
    "mime_type": "application/pdf",
    "file_name": "receipt.pdf",
}


async def test_enqueue_scan_sends_manifest_payload(
    scanner: MalwareScannerClient,
) -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/scan"
        assert request.headers["x-api-key"]
        # content-type is JSON — no multipart anywhere in the body
        assert request.headers["content-type"].startswith("application/json")
        captured["body"] = request.read().decode()
        return httpx.Response(202, json={"job_id": CALLER_JOB_ID, "status": "queued"})

    _attach_mock_transport(scanner, httpx.MockTransport(handler))
    try:
        enqueued = await scanner.enqueue_scan(job_id=CALLER_JOB_ID, **MANIFEST_KWARGS)
    finally:
        await scanner.close()

    assert enqueued.job_id == CALLER_JOB_ID
    body = json.loads(captured["body"])
    assert body == {"job_id": CALLER_JOB_ID, **MANIFEST_KWARGS}


async def test_enqueue_scan_raises_on_http_error(
    scanner: MalwareScannerClient,
) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"detail": "clamd down"})

    _attach_mock_transport(scanner, httpx.MockTransport(handler))
    try:
        with pytest.raises(ScannerEnqueueError):
            await scanner.enqueue_scan(job_id=CALLER_JOB_ID, **MANIFEST_KWARGS)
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
            await scanner.enqueue_scan(job_id=CALLER_JOB_ID, **MANIFEST_KWARGS)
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
            await scanner.enqueue_scan(job_id=CALLER_JOB_ID, **MANIFEST_KWARGS)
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
