"""Tests for scanner-only internal attachment routes."""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from src.attachment.dependencies import get_r2_client
from src.attachment.settings import attachment_settings
from src.main import app


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


def _scanner_headers() -> dict[str, str]:
    return {"X-Scanner-Token": attachment_settings.MALWARE_SCANNER_INTERNAL_TOKEN}


def test_internal_download_rejects_missing_token(client: TestClient) -> None:
    response = client.get("/internal/attachments/scans/job-123/download")
    assert response.status_code == 401


def test_internal_download_returns_presigned_url(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    attachment = MagicMock(
        file_name="receipt.pdf",
        mime_type="application/pdf",
        file_size=123,
        storage_bucket="cashu-attachments",
        storage_key="10/1/abc.pdf",
        scan_status="scanning",
    )

    from src.attachment.repositories import TransactionAttachmentRepository

    monkeypatch.setattr(
        TransactionAttachmentRepository,
        "find_by_scan_job_id",
        AsyncMock(return_value=attachment),
    )

    fake_r2 = AsyncMock()
    fake_r2.get_presigned_download_url.return_value = (
        "https://storage.example/presigned",
        datetime(2026, 4, 9, 12, 0, tzinfo=UTC),
    )
    app.dependency_overrides[get_r2_client] = lambda: fake_r2
    try:
        response = client.get(
            "/internal/attachments/scans/job-123/download",
            headers=_scanner_headers(),
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {
        "url": "https://storage.example/presigned",
        "expires_at": "2026-04-09T12:00:00+0000",
        "storage_bucket": "cashu-attachments",
        "storage_key": "10/1/abc.pdf",
        "file_name": "receipt.pdf",
        "mime_type": "application/pdf",
        "file_size": 123,
    }
    fake_r2.get_presigned_download_url.assert_awaited_once_with(
        "10/1/abc.pdf",
        ttl=attachment_settings.SCANNER_PRESIGN_TTL_SECONDS,
    )


def test_internal_download_rejects_terminal_attachments(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    attachment = MagicMock(scan_status="clean")

    from src.attachment.repositories import TransactionAttachmentRepository

    monkeypatch.setattr(
        TransactionAttachmentRepository,
        "find_by_scan_job_id",
        AsyncMock(return_value=attachment),
    )

    response = client.get(
        "/internal/attachments/scans/job-123/download",
        headers=_scanner_headers(),
    )
    assert response.status_code == 409


def test_internal_download_rejects_unknown_job(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from src.attachment.repositories import TransactionAttachmentRepository

    monkeypatch.setattr(
        TransactionAttachmentRepository,
        "find_by_scan_job_id",
        AsyncMock(return_value=None),
    )

    response = client.get(
        "/internal/attachments/scans/job-123/download",
        headers=_scanner_headers(),
    )
    assert response.status_code == 404
