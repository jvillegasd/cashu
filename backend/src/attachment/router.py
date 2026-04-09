"""Transaction attachment API endpoints."""

from fastapi import APIRouter, BackgroundTasks, Depends, File, UploadFile, status
from src.attachment.constants import (
    SCAN_STATUS_CLEAN,
    SCAN_STATUS_INFECTED,
)
from src.attachment.dependencies import (
    R2ClientDependency,
    require_create_attachment,
    require_delete_attachment,
    require_read_attachment,
)
from src.attachment.exceptions import (
    AttachmentInfected,
    AttachmentNotFound,
    AttachmentNotReady,
)
from src.attachment.schemas import (
    PresignedDownloadOut,
    TransactionAttachmentOut,
)
from src.attachment.service import (
    delete_attachment,
    enqueue_scan_job,
    upload_attachment,
)
from src.auth.dependencies import verified_user
from src.auth.schemas import UserOut
from src.dependencies import (
    TenantableTenantDependency,
    TenantableUnitOfWorkDependency,
)
from src.exceptions import NotFound

router = APIRouter(prefix="/transactions", tags=["Transaction Attachments"])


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
    attachment, file_bytes, mime_type = await upload_attachment(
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
        file_bytes=file_bytes,
        file_name=attachment.file_name,
        mime_type=mime_type,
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
