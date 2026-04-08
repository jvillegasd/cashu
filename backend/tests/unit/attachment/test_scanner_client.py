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


CALLER_JOB_ID = "a" * 32


async def test_enqueue_scan_sends_caller_job_id(
    scanner: MalwareScannerClient,
) -> None:
    captured: dict[str, bytes] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/scan"
        assert request.headers["x-api-key"]
        captured["body"] = request.content
        return httpx.Response(
            202, json={"job_id": CALLER_JOB_ID, "status": "queued"}
        )

    _attach_mock_transport(scanner, httpx.MockTransport(handler))
    try:
        enqueued = await scanner.enqueue_scan(
            job_id=CALLER_JOB_ID,
            file_bytes=b"hello",
            filename="a.txt",
            mime_type="text/plain",
        )
    finally:
        await scanner.close()

    assert enqueued.job_id == CALLER_JOB_ID
    # The caller-supplied id must appear in the multipart body so the
    # scanner uses it as the arq job id.
    assert CALLER_JOB_ID.encode() in captured["body"]


async def test_enqueue_scan_rejects_mismatched_echo(
    scanner: MalwareScannerClient,
) -> None:
    """If the scanner returns a different job_id than we sent, treat it
    as a correlation failure rather than silently drifting."""

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            202, json={"job_id": "different-id", "status": "queued"}
        )

    _attach_mock_transport(scanner, httpx.MockTransport(handler))
    try:
        with pytest.raises(ScannerEnqueueError, match="echoed unexpected"):
            await scanner.enqueue_scan(
                job_id=CALLER_JOB_ID,
                file_bytes=b"hi",
                filename="a.txt",
                mime_type="text/plain",
            )
    finally:
        await scanner.close()


async def test_enqueue_scan_raises_on_http_error(
    scanner: MalwareScannerClient,
) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"detail": "clamd down"})

    _attach_mock_transport(scanner, httpx.MockTransport(handler))
    try:
        with pytest.raises(ScannerEnqueueError):
            await scanner.enqueue_scan(
                job_id=CALLER_JOB_ID,
                file_bytes=b"hi",
                filename="a.txt",
                mime_type="text/plain",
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
                job_id=CALLER_JOB_ID,
                file_bytes=b"hi",
                filename="a.txt",
                mime_type="text/plain",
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
                job_id=CALLER_JOB_ID,
                file_bytes=b"hi",
                filename="a.txt",
                mime_type="text/plain",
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
