"""Attachment business logic — upload, delete, enqueue-scan, apply-verdict.

The scan lifecycle is split across two phases that run in different
processes:

1. **Enqueue** (this process): :func:`upload_attachment` stores the file
   in R2 and creates a ``scan_status='pending'`` row.
   :func:`enqueue_scan_job` is then scheduled as a FastAPI background task
   and POSTs the persisted ``scan_job_id`` to the scanner microservice,
   which later asks Cashu for a fresh presigned R2 download URL. We then
   flip the row to ``scanning``.

2. **Apply verdict** (the scanner worker, delivered here via webhook):
   :func:`apply_scan_result` is called by the webhook router after HMAC
   verification. It resolves the attachment by ``scan_job_id``, quarantines
   the R2 object on ``infected``, and writes the terminal status.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from src.attachment.clients.r2 import R2Client
from src.attachment.clients.scanner import MalwareScannerClient, ScannerEnqueueError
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
from src.attachment.repositories import TransactionAttachmentRepository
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
) -> TransactionAttachment:
    """Validate, store in R2, and persist a new attachment row.

    Returns the created attachment row. The caller is responsible for
    scheduling :func:`enqueue_scan_job` via FastAPI's ``BackgroundTasks``
    so the HTTP response returns immediately.
    """
    # Lock the parent transaction row for the duration of this UoW so
    # concurrent uploads serialize and the count-then-insert below cannot
    # race past ``MAX_ATTACHMENTS_PER_TRANSACTION``. The lock doubles as
    # an existence check; a missing row surfaces as NotFound just like
    # the previous ``get_by_id`` did.
    try:
        await uow.transactions.lock_for_update(transaction_id)
    except NotFound as exc:
        raise TransactionNotFoundForAttachment() from exc

    existing_count = await uow.transaction_attachments.count_for_transaction(
        transaction_id
    )
    if existing_count >= attachment_settings.MAX_ATTACHMENTS_PER_TRANSACTION:
        raise AttachmentLimitReached(
            attachment_settings.MAX_ATTACHMENTS_PER_TRANSACTION
        )

    data = await file.read()
    if len(data) > attachment_settings.max_attachment_size_bytes:
        raise AttachmentFileTooLarge(attachment_settings.MAX_ATTACHMENT_SIZE_MB)
    if not data:
        raise AttachmentUnsupportedFileType()

    detected_mime = detect_mime_type(
        data=data,
        file_name=file.filename or "",
        content_type=file.content_type,
    )
    if detected_mime is None:
        raise AttachmentUnsupportedFileType()

    storage_key = build_storage_key(
        tenant_id=tenant_id,
        transaction_id=transaction_id,
        file_name=file.filename or "file",
    )
    await r2.upload(storage_key, data, detected_mime)

    # Generate the correlation key *before* the row is created so it is
    # persisted atomically with the attachment itself. The scanner
    # accepts it as its own ``job_id``, meaning that even if the later
    # enqueue POST response is lost in transit, cashu already has the
    # key on disk — the eventual signed webhook still matches the
    # attachment row via ``find_by_scan_job_id``.
    scan_job_id = uuid.uuid4().hex

    try:
        attachment = await uow.transaction_attachments.create(
            transaction_id=transaction_id,
            file_name=file.filename or "file",
            file_size=len(data),
            mime_type=detected_mime,
            storage_key=storage_key,
            storage_bucket=r2.bucket,
            scan_status=SCAN_STATUS_PENDING,
            scan_job_id=scan_job_id,
            uploaded_by_user_id=user_id,
        )
    except Exception:
        logger.exception(
            "Attachment DB insert failed, cleaning up R2 object %s", storage_key
        )
        try:
            await r2.delete(storage_key)
        except Exception:  # noqa: BLE001 — best-effort cleanup
            logger.exception("R2 cleanup failed for %s", storage_key)
        raise

    return attachment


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
        raise AttachmentNotFound()

    await r2.delete(attachment.storage_key)
    await uow.transaction_attachments.delete_by_id(attachment_id)


async def enqueue_scan_job(
    *,
    attachment_id: int,
    tenant_id: int,
) -> None:
    """Enqueue the attachment for scanning and flip the row to ``scanning``.

    This coroutine is scheduled via FastAPI's ``BackgroundTasks`` so the
    upload response returns before the scanner is contacted. It owns its
    own :class:`UnitOfWork` because the request-scoped one has already
    been committed and closed by the time this runs.

    The manifest sent to the scanner (``scan_job_id`` + R2 coordinates +
    file metadata) is read from the persisted attachment row — not
    threaded through from the upload handler — so the background task
    signature stays narrow and there is a single source of truth for the
    object's location and size.

    The persisted ``scan_job_id`` doubles as the scanner's arq task id
    and as cashu's correlation key:

    * If the POST succeeds normally, the scanner will later post a
      signed webhook with this same id and :func:`apply_scan_result`
      correlates it trivially.
    * If the POST times out after the scanner accepted the enqueue
      (lost response), the row still carries the id, and the eventual
      webhook still matches. The row may sit in ``error`` for a bit,
      but the late webhook is allowed to transition ``error →
      clean/infected`` so the final state is still correct.
    * If the POST never reached the scanner at all, nothing can
      transition the row and it stays in ``error`` for operator review.

    Without this correlation key, a lost response would strand infected
    R2 objects because the webhook handler had nothing to match against.
    """
    from src.unit_of_work import UnitOfWork

    try:
        async with UnitOfWork(tenant_id=tenant_id) as uow:
            attachment = await uow.transaction_attachments.get_by_id(attachment_id)
            scan_job_id = attachment.scan_job_id
            storage_bucket = attachment.storage_bucket
            storage_key = attachment.storage_key
            file_size = attachment.file_size
            file_name = attachment.file_name
            mime_type = attachment.mime_type
    except NotFound:
        logger.warning(
            "enqueue_scan_job called for missing attachment %s — ignoring",
            attachment_id,
        )
        return

    scanner = MalwareScannerClient()
    try:
        try:
            await scanner.enqueue_scan(
                job_id=scan_job_id,
                attachment_id=attachment_id,
                storage_bucket=storage_bucket,
                storage_key=storage_key,
                file_size=file_size,
                mime_type=mime_type,
                file_name=file_name,
            )
        except ScannerEnqueueError as exc:
            logger.warning(
                "Scanner enqueue failed for attachment %s (scan_job_id=%s): %s",
                attachment_id,
                scan_job_id,
                exc,
            )
            async with UnitOfWork(tenant_id=tenant_id) as uow:
                await uow.transaction_attachments.update_by_id(
                    attachment_id,
                    scan_status=SCAN_STATUS_ERROR,
                    scan_completed_at=datetime.now(UTC),
                    scan_details=f"enqueue_failed: {exc}"[:500],
                )
            return

        async with UnitOfWork(tenant_id=tenant_id) as uow:
            await uow.transaction_attachments.update_by_id(
                attachment_id,
                scan_status=SCAN_STATUS_SCANNING,
            )
        logger.info(
            "Enqueued scan for attachment %s under scan_job_id=%s",
            attachment_id,
            scan_job_id,
        )
    except Exception:
        logger.exception(
            "Unexpected failure enqueueing scan for attachment %s", attachment_id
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


async def apply_scan_result(
    *,
    scan_job_id: str,
    status: str,
    threat_name: str | None,
    detail: str | None,
) -> None:
    """Apply a scanner verdict delivered via the webhook endpoint.

    The webhook handler has already verified the HMAC signature and parsed
    the body by the time this runs. We look up the attachment row by
    ``scan_job_id`` (globally unique, tenant-agnostic), then open a
    tenant-scoped UoW using the tenant id read off the row so all
    downstream writes honour the audit/tenant invariants.

    Idempotent: if the row is already in a terminal status we log and
    return. The scanner retries webhooks on failure and we must never
    double-quarantine or re-delete objects.
    """
    from src.unit_of_work import AsyncSessionLocal, UnitOfWork

    async with AsyncSessionLocal() as session:
        attachment = await TransactionAttachmentRepository.find_by_scan_job_id(
            session, scan_job_id
        )

    if attachment is None:
        logger.warning("Webhook for unknown scan_job_id=%s — ignoring", scan_job_id)
        return

    if attachment.scan_status in (
        SCAN_STATUS_CLEAN,
        SCAN_STATUS_INFECTED,
    ):
        logger.info(
            "Webhook replay for attachment %s (status=%s) — ignoring",
            attachment.id,
            attachment.scan_status,
        )
        return

    tenant_id = attachment.tenant_id
    attachment_id = attachment.id
    storage_key = attachment.storage_key

    r2 = R2Client()
    async with UnitOfWork(tenant_id=tenant_id) as uow:
        if status == "clean":
            await uow.transaction_attachments.update_by_id(
                attachment_id,
                scan_status=SCAN_STATUS_CLEAN,
                scan_completed_at=datetime.now(UTC),
                scan_details=None,
            )
        elif status == "infected":
            try:
                await r2.delete(storage_key)
            except Exception:  # noqa: BLE001 — best-effort quarantine
                logger.exception(
                    "R2 delete during quarantine failed for %s", storage_key
                )
            await uow.transaction_attachments.update_by_id(
                attachment_id,
                scan_status=SCAN_STATUS_INFECTED,
                scan_completed_at=datetime.now(UTC),
                scan_details=threat_name,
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
                    details={"threat_name": threat_name},
                ),
            )
        else:
            await uow.transaction_attachments.update_by_id(
                attachment_id,
                scan_status=SCAN_STATUS_ERROR,
                scan_completed_at=datetime.now(UTC),
                scan_details=detail or "scanner_error",
            )
