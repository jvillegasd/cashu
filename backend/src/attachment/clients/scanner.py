"""HTTP client for the malware-scanner microservice."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Literal

import httpx
from pydantic import BaseModel
from src.attachment.settings import AttachmentSettings, attachment_settings

logger = logging.getLogger(__name__)

ScanStatusLiteral = Literal["clean", "infected", "error"]


class ScanResult(BaseModel):
    """Response shape returned by :class:`MalwareScannerClient.scan`."""

    status: ScanStatusLiteral
    threat_name: str | None = None
    scanned_at: datetime


class MalwareScannerClient:
    """Async httpx wrapper for the cashu-malware-scanner microservice.

    The scanner lives in its own repository (jvillegasd/cashu-malware-scanner)
    and is consumed here via ``MALWARE_SCANNER_URL``. The client owns its
    own :class:`httpx.AsyncClient` so each instance can be closed cleanly.
    Call sites that open their own UoW (e.g. the background scan job)
    construct one ad-hoc and dispose of it in ``finally``.
    """

    def __init__(self, settings: AttachmentSettings | None = None) -> None:
        self._settings = settings or attachment_settings
        self._client = httpx.AsyncClient(
            base_url=self._settings.MALWARE_SCANNER_URL,
            timeout=self._settings.MALWARE_SCANNER_TIMEOUT_SECONDS,
        )

    async def scan(
        self, file_bytes: bytes, filename: str, mime_type: str
    ) -> ScanResult:
        """Submit bytes to the scanner. On transport failure returns ``error``.

        The scanner's network or engine being unavailable is treated as a
        recoverable ``error`` rather than a raised exception so the caller
        (the background task) can mark the attachment row and move on.
        """
        files = {"file": (filename, file_bytes, mime_type)}
        try:
            response = await self._client.post("/scan", files=files)
            response.raise_for_status()
        except (httpx.HTTPError, httpx.TimeoutException) as exc:
            logger.warning("Malware scanner request failed: %s", exc)
            return ScanResult(
                status="error",
                threat_name=None,
                scanned_at=datetime.now(UTC),
            )

        return ScanResult.model_validate(response.json())

    async def health(self) -> bool:
        """Return True if the scanner responds 200 on ``/health``."""
        try:
            response = await self._client.get("/health")
            return response.status_code == 200
        except httpx.HTTPError:
            return False

    async def close(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> "MalwareScannerClient":
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.close()
