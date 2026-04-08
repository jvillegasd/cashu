"""HTTP client for the malware-scanner microservice.

The scanner is asynchronous: this client's job is to enqueue a scan job
and return the ``job_id`` that the scanner will eventually reference when
it POSTs the signed webhook back to ``/webhooks/malware-scan``. The
client never waits for the verdict — that arrives out-of-band.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import httpx
from src.attachment.settings import AttachmentSettings, attachment_settings

logger = logging.getLogger(__name__)


class ScannerEnqueueError(Exception):
    """Raised when the scanner rejects an enqueue request.

    The caller (the upload service) treats this as a recoverable failure —
    the attachment row is still created, but its ``scan_status`` stays
    ``pending`` and ``scan_job_id`` is ``NULL``. A retry pathway can be
    added later; for v1 the operator watches ``scan_status='pending'`` rows
    older than N minutes as the alert signal.
    """


@dataclass(frozen=True)
class EnqueuedScan:
    """Return value of :meth:`MalwareScannerClient.enqueue_scan`."""

    job_id: str


class MalwareScannerClient:
    """Async httpx wrapper for the cashu-malware-scanner microservice.

    The scanner lives in its own repository (jvillegasd/cashu-malware-scanner)
    and is consumed here via ``MALWARE_SCANNER_URL``. The client owns its
    own :class:`httpx.AsyncClient` so each instance can be closed cleanly.
    Call sites construct one ad-hoc and dispose of it in ``finally``.
    """

    def __init__(self, settings: AttachmentSettings | None = None) -> None:
        self._settings = settings or attachment_settings
        self._client = httpx.AsyncClient(
            base_url=self._settings.MALWARE_SCANNER_URL,
            timeout=self._settings.MALWARE_SCANNER_TIMEOUT_SECONDS,
            headers={"X-API-Key": self._settings.MALWARE_SCANNER_API_KEY},
        )

    async def enqueue_scan(
        self,
        *,
        job_id: str,
        file_bytes: bytes,
        filename: str,
        mime_type: str,
    ) -> EnqueuedScan:
        """POST a file to ``/scan`` under a caller-supplied ``job_id``.

        The scanner echoes the job id back in the ``202 Accepted`` body
        and uses it as the arq task id on its side, so a retry with the
        same id is idempotent: the scanner either enqueues it fresh or
        recognises a duplicate and returns the same id without re-
        enqueuing. This gives us end-to-end idempotency across a lost
        HTTP response — the caller already has ``job_id`` persisted on
        the attachment row before the POST runs.

        The callback URL is configured on the scanner side (there's
        exactly one trusted caller — this backend — on the shared
        internal network) so we do not pass it per-request.

        Raises :class:`ScannerEnqueueError` on any transport or HTTP
        error; callers flip the attachment row to ``error`` in that
        case, but a late webhook can still promote it to clean/infected
        because the correlation key was persisted before the POST.
        """
        files = {"file": (filename, file_bytes, mime_type)}
        data = {"job_id": job_id}
        try:
            response = await self._client.post("/scan", files=files, data=data)
            response.raise_for_status()
        except (httpx.HTTPError, httpx.TimeoutException) as exc:
            logger.warning("Malware scanner enqueue failed: %s", exc)
            raise ScannerEnqueueError(str(exc)) from exc

        body = response.json()
        returned_id = body.get("job_id")
        if not returned_id or not isinstance(returned_id, str):
            raise ScannerEnqueueError(f"Scanner returned unexpected body: {body!r}")
        if returned_id != job_id:
            # A well-behaved scanner echoes our id back verbatim. If it
            # doesn't, the correlation guarantee is broken and we refuse
            # to proceed rather than silently drift.
            raise ScannerEnqueueError(
                f"Scanner echoed unexpected job_id: sent={job_id!r} got={returned_id!r}"
            )
        return EnqueuedScan(job_id=returned_id)

    async def health(self) -> bool:
        """Return True if the scanner responds 200 on ``/health``.

        ``/health`` is unauthenticated on the scanner side so we do not
        need the API key header to be valid here — but the client sends it
        anyway since it is baked into the httpx instance. The scanner
        ignores unknown headers on ``/health``.
        """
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
