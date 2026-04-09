"""Attachment domain Pydantic schemas."""

from typing import ClassVar, Optional

from src.schemas import BaseFilterSet, FilterField, Schema, UTCDatetime


class TransactionAttachmentFilterSet(BaseFilterSet):
    transaction_id: ClassVar[FilterField] = FilterField(
        field_name="transaction_id", allowed_operators=["[eq]"]
    )
    scan_status: ClassVar[FilterField] = FilterField(
        field_name="scan_status", allowed_operators=["[eq]", "[ne]"]
    )


class TransactionAttachmentOut(Schema):
    """Row returned by list/detail endpoints."""

    id: int
    transaction_id: int
    file_name: str
    file_size: int
    mime_type: str
    scan_status: str
    scan_details: Optional[str] = None
    scan_completed_at: Optional[UTCDatetime] = None
    uploaded_by_user_id: int
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None


class PresignedDownloadOut(Schema):
    """Response for the download endpoint — short-lived URL the browser opens."""

    url: str
    expires_at: UTCDatetime


class ScannerDownloadOut(PresignedDownloadOut):
    """Scanner-only response with the object manifest plus a presigned URL.

    Returned by ``GET /internal/attachments/scans/{scan_job_id}/download``.
    The scanner worker uses ``url`` to stream the object into clamd and
    the remaining fields to validate integrity (expected size) and
    reconstruct the filename for logging/verdict payloads.

    Matches the scanner's ``DownloadGrant`` schema exactly:
    ``url, expires_at, file_name, mime_type, file_size``.
    """

    file_name: str
    mime_type: str
    file_size: int
