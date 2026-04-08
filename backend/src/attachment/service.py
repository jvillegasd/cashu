"""Attachment business logic — upload, delete, async malware scan."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from src.attachment.clients.r2 import R2Client
from src.attachment.clients.scanner import MalwareScannerClient, ScanResult
from src.attachment.constants import (
    ATTACHMENT_QUARANTINED,
    SCAN_STATUS_CLEAN,
    SCAN_STATUS_ERROR,
    SCAN_STATUS_INFECTED,
    SCAN_STATUS_PENDING,
    SCAN_STATUS_SCANNING,
)
from src.attachment.exceptions import (
    AttachmentFileTooLarge,
    AttachmentLimitReached,
    AttachmentNotFound,
    AttachmentUnsupportedFileType,
    TransactionNotFoundForAttachment,
)
from src.attachment.models import TransactionAttachment
from src.attachment.settings import attachment_settings
from src.attachment.storage import build_storage_key, detect_mime_type
from src.audit.schemas import AuditEventIn
from src.audit.service import log_audit_event
from src.exceptions import NotFound

if TYPE_CHECKING:
    from fastapi import UploadFile
    from src.interfaces import IUnitOfWork

logger = logging.getLogger(__name__)


async def upload_attachment(
    *,
    transaction_id: int,
    tenant_id: int,
    file: "UploadFile",
    user_id: int,
    uow: "IUnitOfWork",
    r2: R2Client,
) -> tuple[TransactionAttachment, bytes, str]:
    """Validate, store in R2, and persist a new attachment row.

    Returns ``(attachment, file_bytes, detected_mime)`` — the caller is
    responsible for scheduling :func:`run_background_scan` via FastAPI's
    ``BackgroundTasks`` using these values so the HTTP response returns
    immediately. The file bytes are handed back rather than re-read from
    R2 so the scanner sees the exact bytes the client sent.
    """
    # 1. Verify the transaction exists for this tenant.
    try:
        await uow.transactions.get_by_id(transaction_id)
    except NotFound as exc:
        raise TransactionNotFoundForAttachment() from exc

    # 2. Enforce per-transaction attachment count limit.
    existing_count = await uow.transaction_attachments.count_for_transaction(
        transaction_id
    )
    if existing_count >= attachment_settings.MAX_ATTACHMENTS_PER_TRANSACTION:
        raise AttachmentLimitReached(
            attachment_settings.MAX_ATTACHMENTS_PER_TRANSACTION
        )

    # 3. Read bytes and enforce size limit.
    data = await file.read()
    if len(data) > attachment_settings.max_attachment_size_bytes:
        raise AttachmentFileTooLarge(attachment_settings.MAX_ATTACHMENT_SIZE_MB)
    if not data:
        raise AttachmentUnsupportedFileType()

    # 4. Detect real MIME type from magic bytes + extension fallback.
    detected_mime = detect_mime_type(
        data=data,
        file_name=file.filename or "",
        content_type=file.content_type,
    )
    if detected_mime is None:
        raise AttachmentUnsupportedFileType()

    # 5. Build storage key and upload to R2.
    storage_key = build_storage_key(
        tenant_id=tenant_id,
        transaction_id=transaction_id,
        file_name=file.filename or "file",
    )
    await r2.upload(storage_key, data, detected_mime)

    # 6. Persist the DB row. BaseRepository auto-emits the CREATE audit entry.
    try:
        attachment = await uow.transaction_attachments.create(
            transaction_id=transaction_id,
            file_name=file.filename or "file",
            file_size=len(data),
            mime_type=detected_mime,
            storage_key=storage_key,
            storage_bucket=r2.bucket,
            scan_status=SCAN_STATUS_PENDING,
            uploaded_by_user_id=user_id,
        )
    except Exception:
        # If the DB insert fails after R2 upload, best-effort clean up the
        # orphaned object so we don't accumulate untracked files.
        logger.exception(
            "Attachment DB insert failed, cleaning up R2 object %s", storage_key
        )
        try:
            await r2.delete(storage_key)
        except Exception:  # noqa: BLE001 — best-effort cleanup
            logger.exception("R2 cleanup failed for %s", storage_key)
        raise

    return attachment, data, detected_mime


async def delete_attachment(
    *,
    attachment_id: int,
    transaction_id: int,
    uow: "IUnitOfWork",
    r2: R2Client,
) -> None:
    """Soft-delete an attachment row and best-effort remove it from R2."""
    try:
        attachment = await uow.transaction_attachments.get_by_id(attachment_id)
    except NotFound as exc:
        raise AttachmentNotFound() from exc

    if attachment.transaction_id != transaction_id:
        # Attachment belongs to a different transaction — hide its existence.
        raise AttachmentNotFound()

    # Delete from R2 first so a failure leaves the DB row intact for retry.
    await r2.delete(attachment.storage_key)
    await uow.transaction_attachments.delete_by_id(attachment_id)


async def run_background_scan(
    *,
    attachment_id: int,
    tenant_id: int,
    file_bytes: bytes,
    file_name: str,
    mime_type: str,
) -> None:
    """Scan an attachment asynchronously after the upload response is sent.

    This coroutine is scheduled via FastAPI's ``BackgroundTasks``. It owns
    its own :class:`UnitOfWork` because the request-scoped one has already
    been committed and closed by the time this runs.

    audit_context is intentionally None — :class:`BaseRepository` silently
    skips auto-audit in that case per the UnitOfWork docstring, and the
    semantic ``attachment_quarantined`` event is emitted explicitly by this
    function when a scan flags malware.
    """
    from src.unit_of_work import UnitOfWork

    scanner = MalwareScannerClient()
    r2 = R2Client()
    try:
        # First transaction: mark as scanning so the UI can show a spinner.
        async with UnitOfWork(tenant_id=tenant_id) as uow:
            try:
                attachment = await uow.transaction_attachments.get_by_id(attachment_id)
            except NotFound:
                logger.warning(
                    "Background scan skipped — attachment %s not found",
                    attachment_id,
                )
                return
            await uow.transaction_attachments.update_by_id(
                attachment_id, scan_status=SCAN_STATUS_SCANNING
            )
            storage_key = attachment.storage_key

        # Actual network call happens outside any DB transaction so a slow
        # scanner never holds a Postgres connection open.
        result: ScanResult = await scanner.scan(file_bytes, file_name, mime_type)

        # Second transaction: apply the scan verdict.
        async with UnitOfWork(tenant_id=tenant_id) as uow:
            if result.status == "clean":
                await uow.transaction_attachments.update_by_id(
                    attachment_id,
                    scan_status=SCAN_STATUS_CLEAN,
                    scan_completed_at=datetime.now(UTC),
                    scan_details=None,
                )
            elif result.status == "infected":
                # Quarantine: delete from R2 and flag in the DB for the audit trail.
                try:
                    await r2.delete(storage_key)
                except Exception:  # noqa: BLE001
                    logger.exception(
                        "R2 delete during quarantine failed for %s", storage_key
                    )
                await uow.transaction_attachments.update_by_id(
                    attachment_id,
                    scan_status=SCAN_STATUS_INFECTED,
                    scan_completed_at=datetime.now(UTC),
                    scan_details=result.threat_name,
                )
                await log_audit_event(
                    uow,
                    AuditEventIn(
                        action=ATTACHMENT_QUARANTINED,
                        resource_type="transaction_attachment",
                        resource_id=attachment_id,
                        user_id=None,
                        tenant_id=tenant_id,
                        ip_address=None,
                        user_agent=None,
                        details={"threat_name": result.threat_name},
                    ),
                )
            else:
                await uow.transaction_attachments.update_by_id(
                    attachment_id,
                    scan_status=SCAN_STATUS_ERROR,
                    scan_completed_at=datetime.now(UTC),
                    scan_details="scanner_error",
                )
    except Exception:
        logger.exception(
            "Unexpected failure in background scan for attachment %s",
            attachment_id,
        )
        try:
            async with UnitOfWork(tenant_id=tenant_id) as uow:
                await uow.transaction_attachments.update_by_id(
                    attachment_id,
                    scan_status=SCAN_STATUS_ERROR,
                    scan_completed_at=datetime.now(UTC),
                    scan_details="internal_error",
                )
        except Exception:  # noqa: BLE001
            logger.exception("Failed to mark attachment %s as errored", attachment_id)
    finally:
        await scanner.close()
