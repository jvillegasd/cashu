"""Transaction attachment API endpoints."""

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from src.attachment.constants import (
    SCAN_STATUS_CLEAN,
    SCAN_STATUS_INFECTED,
)
from src.attachment.dependencies import (
    R2ClientDependency,
    require_create_attachment,
    require_delete_attachment,
    require_internal_scanner_token,
    require_read_attachment,
)
from src.attachment.exceptions import (
    AttachmentInfected,
    AttachmentNotFound,
    AttachmentNotReady,
)
from src.attachment.schemas import (
    PresignedDownloadOut,
    ScannerDownloadOut,
    TransactionAttachmentOut,
)
from src.attachment.service import (
    delete_attachment,
    enqueue_scan_job,
    upload_attachment,
)
from src.attachment.settings import attachment_settings
from src.auth.dependencies import verified_user
from src.auth.schemas import UserOut
from src.dependencies import (
    TenantableTenantDependency,
    TenantableUnitOfWorkDependency,
)
from src.exceptions import NotFound

router = APIRouter(prefix="/transactions", tags=["Transaction Attachments"])
internal_router = APIRouter(
    prefix="/internal/attachments", tags=["Internal Attachments"]
)


@router.post(
    "/{transaction_id}/attachments",
    response_model=TransactionAttachmentOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[require_create_attachment],
)
async def upload_transaction_attachment(
    transaction_id: int,
    uow: TenantableUnitOfWorkDependency,
    tenant_id: TenantableTenantDependency,
    r2: R2ClientDependency,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    user: UserOut = Depends(verified_user),
):
    attachment = await upload_attachment(
        transaction_id=transaction_id,
        tenant_id=tenant_id,
        file=file,
        user_id=user.id,
        uow=uow,
        r2=r2,
    )
    # Schedule the scanner enqueue to run after this response is sent.
    # The scanner will post back the verdict to our webhook endpoint when
    # it finishes — see ``src/attachment/webhooks.py``. The scan_job_id
    # was already persisted on the attachment row at insert time so that
    # a late webhook can correlate even if the upcoming POST response is
    # lost in transit.
    background_tasks.add_task(
        enqueue_scan_job,
        attachment_id=attachment.id,
        tenant_id=tenant_id,
        scan_job_id=attachment.scan_job_id,
    )
    return TransactionAttachmentOut.model_validate(attachment, from_attributes=True)


@router.get(
    "/{transaction_id}/attachments",
    response_model=list[TransactionAttachmentOut],
    dependencies=[require_read_attachment],
)
async def list_transaction_attachments(
    transaction_id: int,
    uow: TenantableUnitOfWorkDependency,
):
    rows = await uow.transaction_attachments.list_for_transaction(transaction_id)
    return [
        TransactionAttachmentOut.model_validate(row, from_attributes=True)
        for row in rows
    ]


@router.get(
    "/{transaction_id}/attachments/{attachment_id}",
    response_model=TransactionAttachmentOut,
    dependencies=[require_read_attachment],
)
async def get_transaction_attachment(
    transaction_id: int,
    attachment_id: int,
    uow: TenantableUnitOfWorkDependency,
):
    try:
        attachment = await uow.transaction_attachments.get_by_id(attachment_id)
    except NotFound as exc:
        raise AttachmentNotFound() from exc
    if attachment.transaction_id != transaction_id:
        raise AttachmentNotFound()
    return TransactionAttachmentOut.model_validate(attachment, from_attributes=True)


@router.get(
    "/{transaction_id}/attachments/{attachment_id}/download",
    response_model=PresignedDownloadOut,
    dependencies=[require_read_attachment],
)
async def download_transaction_attachment(
    transaction_id: int,
    attachment_id: int,
    uow: TenantableUnitOfWorkDependency,
    r2: R2ClientDependency,
):
    try:
        attachment = await uow.transaction_attachments.get_by_id(attachment_id)
    except NotFound as exc:
        raise AttachmentNotFound() from exc
    if attachment.transaction_id != transaction_id:
        raise AttachmentNotFound()
    if attachment.scan_status == SCAN_STATUS_INFECTED:
        raise AttachmentInfected(attachment.scan_details)
    if attachment.scan_status != SCAN_STATUS_CLEAN:
        raise AttachmentNotReady()

    url, expires_at = await r2.get_presigned_download_url(
        attachment.storage_key, filename=attachment.file_name
    )
    return PresignedDownloadOut(url=url, expires_at=expires_at)


@router.delete(
    "/{transaction_id}/attachments/{attachment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[require_delete_attachment],
)
async def delete_transaction_attachment(
    transaction_id: int,
    attachment_id: int,
    uow: TenantableUnitOfWorkDependency,
    r2: R2ClientDependency,
):
    await delete_attachment(
        attachment_id=attachment_id,
        transaction_id=transaction_id,
        uow=uow,
        r2=r2,
    )
    return None


@internal_router.get(
    "/scans/{scan_job_id}/download",
    response_model=ScannerDownloadOut,
    dependencies=[Depends(require_internal_scanner_token)],
)
async def get_internal_scan_download(
    scan_job_id: str,
    r2: R2ClientDependency,
):
    """Mint a fresh presigned GET URL for the scanner worker.

    Authenticated with ``X-Scanner-Token`` (shared secret, distinct from
    the end-user RBAC stack) and gated on the attachment still being in
    a scannable status. A terminal row is rejected with 409 so that a
    stray scanner call can never bypass the user-facing download route
    — clean downloads always go through the RBAC-protected handler above.
    """
    from src.attachment.repositories import TransactionAttachmentRepository
    from src.unit_of_work import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        attachment = await TransactionAttachmentRepository.find_by_scan_job_id(
            session,
            scan_job_id,
        )

    if attachment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attachment not found for scan job",
        )
    if attachment.scan_status in (SCAN_STATUS_CLEAN, SCAN_STATUS_INFECTED):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Attachment is no longer scannable",
        )

    # No filename= — the scanner streams the object into clamd and never
    # needs a Content-Disposition header. Tighter TTL than user downloads
    # because the worker fetches immediately.
    url, expires_at = await r2.get_presigned_download_url(
        attachment.storage_key,
        ttl=attachment_settings.SCANNER_PRESIGN_TTL_SECONDS,
    )
    return ScannerDownloadOut(
        url=url,
        expires_at=expires_at,
        storage_bucket=attachment.storage_bucket,
        storage_key=attachment.storage_key,
        file_name=attachment.file_name,
        mime_type=attachment.mime_type,
        file_size=attachment.file_size,
    )
