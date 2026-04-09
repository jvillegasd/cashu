"""Attachment domain HTTP exceptions."""

from fastapi import HTTPException, status


class AttachmentNotFound(HTTPException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attachment not found",
        )


class TransactionNotFoundForAttachment(HTTPException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found",
        )


class AttachmentFileTooLarge(HTTPException):
    def __init__(self, max_size_mb: int) -> None:
        super().__init__(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File size exceeds the maximum allowed ({max_size_mb} MB)",
        )


class AttachmentUnsupportedFileType(HTTPException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                "Unsupported file type. Allowed: text, CSV, Markdown, "
                "JPEG, PNG, GIF, WebP, PDF."
            ),
        )


class AttachmentLimitReached(HTTPException):
    def __init__(self, limit: int) -> None:
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Transaction already has the maximum of {limit} attachments",
        )


class AttachmentInfected(HTTPException):
    def __init__(self, threat_name: str | None = None) -> None:
        detail = "Attachment was flagged by malware scan and is no longer available"
        if threat_name:
            detail = f"{detail}: {threat_name}"
        super().__init__(status_code=status.HTTP_410_GONE, detail=detail)


class AttachmentNotReady(HTTPException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_425_TOO_EARLY,
            detail="Attachment is still being scanned, try again shortly",
        )


class AttachmentStorageError(HTTPException):
    def __init__(self, detail: str = "Attachment storage backend unavailable") -> None:
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )
