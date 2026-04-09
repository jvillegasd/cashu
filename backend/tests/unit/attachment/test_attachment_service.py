"""Unit tests for the attachment service layer."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from src.attachment.exceptions import (
    AttachmentFileTooLarge,
    AttachmentLimitReached,
    AttachmentNotFound,
    AttachmentUnsupportedFileType,
    TransactionNotFoundForAttachment,
)
from src.attachment.service import delete_attachment, upload_attachment
from src.attachment.settings import attachment_settings
from src.exceptions import NotFound


def _make_uow(
    *,
    transaction_exists: bool = True,
    existing_count: int = 0,
    attachment: MagicMock | None = None,
):
    """Build a mock UoW with the repo surface the service touches."""
    uow = AsyncMock()

    if transaction_exists:
        uow.transactions.lock_for_update.return_value = None
    else:
        uow.transactions.lock_for_update.side_effect = NotFound()

    uow.transaction_attachments.count_for_transaction.return_value = existing_count

    created = attachment or MagicMock(
        id=99,
        storage_key="1/1/abc.pdf",
        transaction_id=1,
        scan_job_id="preexisting-scan-job-id",
    )
    uow.transaction_attachments.create.return_value = created
    uow.transaction_attachments.get_by_id.return_value = created
    uow.transaction_attachments.delete_by_id.return_value = True
    return uow


def _make_upload_file(
    data: bytes = b"%PDF-1.7\nhello",
    filename: str = "receipt.pdf",
    content_type: str = "application/pdf",
) -> MagicMock:
    file = MagicMock()
    file.filename = filename
    file.content_type = content_type
    file.read = AsyncMock(return_value=data)
    return file


def _make_r2() -> AsyncMock:
    r2 = AsyncMock()
    r2.bucket = "cashu-attachments"
    return r2


# ── upload_attachment ───────────────────────────────────────────


class TestUploadAttachment:
    async def test_happy_path_uploads_to_r2_and_persists_row(self) -> None:
        uow = _make_uow()
        r2 = _make_r2()
        file = _make_upload_file()

        attachment = await upload_attachment(
            transaction_id=1,
            tenant_id=10,
            file=file,
            user_id=7,
            uow=uow,
            r2=r2,
        )

        r2.upload.assert_awaited_once()
        upload_args = r2.upload.await_args
        storage_key = upload_args.args[0]
        assert storage_key.startswith("10/1/")
        assert upload_args.args[1].startswith(b"%PDF-")
        assert upload_args.args[2] == "application/pdf"
        uow.transaction_attachments.create.assert_awaited_once()
        assert attachment is uow.transaction_attachments.create.return_value

    async def test_missing_transaction_raises_404(self) -> None:
        uow = _make_uow(transaction_exists=False)
        r2 = _make_r2()

        with pytest.raises(TransactionNotFoundForAttachment):
            await upload_attachment(
                transaction_id=999,
                tenant_id=10,
                file=_make_upload_file(),
                user_id=7,
                uow=uow,
                r2=r2,
            )

        r2.upload.assert_not_called()
        uow.transaction_attachments.create.assert_not_called()

    async def test_exceeding_attachment_limit_raises(self) -> None:
        uow = _make_uow(
            existing_count=attachment_settings.MAX_ATTACHMENTS_PER_TRANSACTION
        )
        r2 = _make_r2()

        with pytest.raises(AttachmentLimitReached):
            await upload_attachment(
                transaction_id=1,
                tenant_id=10,
                file=_make_upload_file(),
                user_id=7,
                uow=uow,
                r2=r2,
            )

        r2.upload.assert_not_called()

    async def test_oversized_file_rejected(self) -> None:
        uow = _make_uow()
        r2 = _make_r2()
        oversized = b"\xff\xd8\xff" + b"A" * (
            attachment_settings.max_attachment_size_bytes + 1
        )
        file = _make_upload_file(
            data=oversized, filename="big.jpg", content_type="image/jpeg"
        )

        with pytest.raises(AttachmentFileTooLarge):
            await upload_attachment(
                transaction_id=1,
                tenant_id=10,
                file=file,
                user_id=7,
                uow=uow,
                r2=r2,
            )

        r2.upload.assert_not_called()

    async def test_unsupported_file_type_rejected(self) -> None:
        uow = _make_uow()
        r2 = _make_r2()
        file = _make_upload_file(
            data=b"MZ\x90\x00",  # PE executable magic bytes
            filename="virus.exe",
            content_type="application/x-msdownload",
        )

        with pytest.raises(AttachmentUnsupportedFileType):
            await upload_attachment(
                transaction_id=1,
                tenant_id=10,
                file=file,
                user_id=7,
                uow=uow,
                r2=r2,
            )

        r2.upload.assert_not_called()

    async def test_empty_file_rejected(self) -> None:
        uow = _make_uow()
        r2 = _make_r2()
        file = _make_upload_file(data=b"", filename="empty.pdf")

        with pytest.raises(AttachmentUnsupportedFileType):
            await upload_attachment(
                transaction_id=1,
                tenant_id=10,
                file=file,
                user_id=7,
                uow=uow,
                r2=r2,
            )

    async def test_locks_parent_transaction_before_counting(self) -> None:
        """Regression for PR#39 review: the count-then-insert TOCTOU on
        MAX_ATTACHMENTS_PER_TRANSACTION is closed by taking a row-level
        lock on the parent transaction first so concurrent uploads
        serialize.
        """
        uow = _make_uow()
        r2 = _make_r2()

        call_order: list[str] = []
        uow.transactions.lock_for_update.side_effect = lambda _id: (
            call_order.append("lock") or None
        )
        uow.transaction_attachments.count_for_transaction.side_effect = lambda _id: (
            call_order.append("count") or 0
        )

        await upload_attachment(
            transaction_id=1,
            tenant_id=10,
            file=_make_upload_file(),
            user_id=7,
            uow=uow,
            r2=r2,
        )

        assert call_order == ["lock", "count"], call_order

    async def test_scan_job_id_persisted_at_create_time(self) -> None:
        """Regression for PR#39 review: the correlation key must be
        written on the attachment row *before* the scanner POST runs,
        so a lost response still leaves the row matchable by the
        eventual signed webhook.
        """
        uow = _make_uow()
        r2 = _make_r2()

        await upload_attachment(
            transaction_id=1,
            tenant_id=10,
            file=_make_upload_file(),
            user_id=7,
            uow=uow,
            r2=r2,
        )

        create_kwargs = uow.transaction_attachments.create.await_args.kwargs
        assert "scan_job_id" in create_kwargs
        assert isinstance(create_kwargs["scan_job_id"], str)
        # Hex UUID without dashes — 32 characters.
        assert len(create_kwargs["scan_job_id"]) == 32

    async def test_db_failure_cleans_up_r2_object(self) -> None:
        uow = _make_uow()
        uow.transaction_attachments.create.side_effect = RuntimeError("boom")
        r2 = _make_r2()
        file = _make_upload_file()

        with pytest.raises(RuntimeError, match="boom"):
            await upload_attachment(
                transaction_id=1,
                tenant_id=10,
                file=file,
                user_id=7,
                uow=uow,
                r2=r2,
            )

        r2.upload.assert_awaited_once()
        r2.delete.assert_awaited_once()


# ── delete_attachment ───────────────────────────────────────────


class TestDeleteAttachment:
    async def test_deletes_row_and_r2_object(self) -> None:
        attachment = MagicMock(id=5, transaction_id=1, storage_key="10/1/abc.pdf")
        uow = _make_uow(attachment=attachment)
        r2 = _make_r2()

        await delete_attachment(attachment_id=5, transaction_id=1, uow=uow, r2=r2)

        r2.delete.assert_awaited_once_with("10/1/abc.pdf")
        uow.transaction_attachments.delete_by_id.assert_awaited_once_with(5)

    async def test_missing_attachment_raises_404(self) -> None:
        uow = _make_uow()
        uow.transaction_attachments.get_by_id.side_effect = NotFound()
        r2 = _make_r2()

        with pytest.raises(AttachmentNotFound):
            await delete_attachment(attachment_id=999, transaction_id=1, uow=uow, r2=r2)

    async def test_attachment_belonging_to_other_transaction_hidden(self) -> None:
        attachment = MagicMock(id=5, transaction_id=999, storage_key="10/999/abc.pdf")
        uow = _make_uow(attachment=attachment)
        r2 = _make_r2()

        with pytest.raises(AttachmentNotFound):
            await delete_attachment(attachment_id=5, transaction_id=1, uow=uow, r2=r2)

        r2.delete.assert_not_called()
