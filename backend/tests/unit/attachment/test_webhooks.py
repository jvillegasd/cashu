"""Tests for the malware-scanner webhook receiver.

The webhook is an externally-facing endpoint hit by the scanner worker,
so these tests exercise signature verification, replay rejection, and
the pass-through to ``apply_scan_result``. The service layer itself is
mocked — its DB/R2 side effects are covered separately.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from src.attachment.settings import attachment_settings
from src.main import app


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


def _sign(body: bytes, secret: str, timestamp: int) -> dict[str, str]:
    digest = hmac.new(
        secret.encode(),
        f"{timestamp}.".encode() + body,
        hashlib.sha256,
    ).hexdigest()
    return {
        "X-Timestamp": str(timestamp),
        "X-Signature": f"sha256={digest}",
    }


def _payload(job_id: str = "job-abc", status: str = "clean") -> bytes:
    return json.dumps(
        {
            "job_id": job_id,
            "status": status,
            "threat_name": None if status == "clean" else "Eicar-Test-Signature",
            "scanned_at": "2026-04-07T00:00:00+00:00",
            "detail": None,
        },
        separators=(",", ":"),
    ).encode()


def test_webhook_rejects_missing_headers(client: TestClient) -> None:
    response = client.post("/webhooks/malware-scan", content=_payload())
    assert response.status_code == 401


def test_webhook_rejects_unknown_signature_scheme(client: TestClient) -> None:
    body = _payload()
    response = client.post(
        "/webhooks/malware-scan",
        content=body,
        headers={"X-Timestamp": str(int(time.time())), "X-Signature": "md5=bad"},
    )
    assert response.status_code == 401


def test_webhook_rejects_malformed_timestamp(client: TestClient) -> None:
    body = _payload()
    response = client.post(
        "/webhooks/malware-scan",
        content=body,
        headers={"X-Timestamp": "not-a-number", "X-Signature": "sha256=abc"},
    )
    assert response.status_code == 400


def test_webhook_rejects_stale_timestamp(client: TestClient) -> None:
    body = _payload()
    stale_ts = int(time.time()) - (
        attachment_settings.MALWARE_SCANNER_CALLBACK_MAX_AGE_SECONDS + 60
    )
    headers = _sign(
        body, attachment_settings.MALWARE_SCANNER_CALLBACK_SECRET, stale_ts
    )
    response = client.post("/webhooks/malware-scan", content=body, headers=headers)
    assert response.status_code == 400


def test_webhook_rejects_bad_signature(client: TestClient) -> None:
    body = _payload()
    headers = _sign(body, "wrong-secret", int(time.time()))
    response = client.post("/webhooks/malware-scan", content=body, headers=headers)
    assert response.status_code == 403


def test_webhook_rejects_malformed_body(client: TestClient) -> None:
    bad_body = b'{"not": "a scan result"}'
    headers = _sign(
        bad_body, attachment_settings.MALWARE_SCANNER_CALLBACK_SECRET, int(time.time())
    )
    response = client.post(
        "/webhooks/malware-scan", content=bad_body, headers=headers
    )
    assert response.status_code == 422


def test_webhook_applies_clean_verdict(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # ``apply_scan_result`` is resolved at the webhook module scope — patch
    # it there so the router imports the mocked version.
    stub = AsyncMock(return_value=None)
    from src.attachment import webhooks as webhooks_module

    monkeypatch.setattr(webhooks_module, "apply_scan_result", stub)

    body = _payload(job_id="job-xyz", status="clean")
    headers = _sign(
        body, attachment_settings.MALWARE_SCANNER_CALLBACK_SECRET, int(time.time())
    )
    response = client.post("/webhooks/malware-scan", content=body, headers=headers)

    assert response.status_code == 204
    stub.assert_awaited_once()
    kwargs = stub.await_args.kwargs
    assert kwargs["scan_job_id"] == "job-xyz"
    assert kwargs["status"] == "clean"
    assert kwargs["threat_name"] is None


def test_webhook_applies_infected_verdict(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    stub = AsyncMock(return_value=None)
    from src.attachment import webhooks as webhooks_module

    monkeypatch.setattr(webhooks_module, "apply_scan_result", stub)

    body = _payload(job_id="job-bad", status="infected")
    headers = _sign(
        body, attachment_settings.MALWARE_SCANNER_CALLBACK_SECRET, int(time.time())
    )
    response = client.post("/webhooks/malware-scan", content=body, headers=headers)

    assert response.status_code == 204
    kwargs = stub.await_args.kwargs
    assert kwargs["status"] == "infected"
    assert kwargs["threat_name"] == "Eicar-Test-Signature"
