"""Inbound webhook endpoint for the malware-scanner microservice.

The scanner posts a signed payload here once a scan completes. Signature
verification follows the same scheme the scanner uses to sign:

    HMAC-SHA256(secret, f"{timestamp}.{raw_body}") == hex(X-Signature)

We also enforce a freshness window on ``X-Timestamp`` so a captured
webhook cannot be replayed indefinitely.

The endpoint is **not** behind the tenantable RBAC stack — it's hit by an
external service that has no cashu session. Authentication comes entirely
from the HMAC signature + the fact that only the scanner knows the shared
secret.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel, ValidationError
from src.attachment.service import apply_scan_result
from src.attachment.settings import attachment_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


class MalwareScanWebhookBody(BaseModel):
    """Wire shape of the payload posted by the scanner worker.

    Matches the scanner's ``ScanResult`` model (serialised via
    ``model_dump(mode="json")``) plus the ``job_id`` envelope added by
    ``deliver_scan_result``.
    """

    job_id: str
    status: Literal["clean", "infected", "error"]
    threat_name: str | None = None
    scanned_at: str
    detail: str | None = None
    filename: str | None = None
    mime_type: str | None = None


def _verify_signature(
    raw_body: bytes, signature_header: str, timestamp_header: str
) -> None:
    """Verify X-Signature + X-Timestamp match the HMAC the scanner signed with.

    Raises 401 if the headers are missing/malformed, 400 if the timestamp is
    outside the freshness window, and 403 if the signature does not match.
    Using a mix of status codes keeps the failure mode observable without
    leaking why a specific request was rejected (timing attacks on the
    digest itself are prevented by ``hmac.compare_digest``).
    """
    if not signature_header or not timestamp_header:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing webhook signature headers",
        )

    if not signature_header.startswith("sha256="):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unsupported signature scheme",
        )

    try:
        ts = int(timestamp_header)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed X-Timestamp",
        ) from exc

    age = abs(int(time.time()) - ts)
    if age > attachment_settings.MALWARE_SCANNER_CALLBACK_MAX_AGE_SECONDS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Webhook timestamp outside acceptable window",
        )

    expected = hmac.new(
        attachment_settings.MALWARE_SCANNER_CALLBACK_SECRET.encode(),
        f"{ts}.".encode() + raw_body,
        hashlib.sha256,
    ).hexdigest()
    provided = signature_header[len("sha256=") :]

    if not hmac.compare_digest(expected, provided):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Webhook signature mismatch",
        )


@router.post("/malware-scan")
async def malware_scan_webhook(request: Request) -> Response:
    """Receive a scan verdict from the scanner worker.

    The scanner retries failing webhooks per its ``WorkerSettings.max_tries``
    config, so this handler must be idempotent: if the attachment row has
    already moved to a terminal status (``clean`` or ``infected``) we log
    and return 204 rather than re-applying. That lives in
    :func:`src.attachment.service.apply_scan_result`.
    """
    raw_body = await request.body()
    _verify_signature(
        raw_body=raw_body,
        signature_header=request.headers.get("X-Signature", ""),
        timestamp_header=request.headers.get("X-Timestamp", ""),
    )

    try:
        payload = MalwareScanWebhookBody.model_validate_json(raw_body)
    except ValidationError as exc:
        logger.warning("Malformed malware-scan webhook body: %s", exc)
        raise HTTPException(
            status_code=422,
            detail="Invalid webhook payload",
        ) from exc

    await apply_scan_result(
        scan_job_id=payload.job_id,
        status=payload.status,
        threat_name=payload.threat_name,
        detail=payload.detail,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
