"""Attachment domain constants."""

# RBAC permission names
READ_ATTACHMENT_PERMISSION = "read_transaction_attachment"
CREATE_ATTACHMENT_PERMISSION = "create_transaction_attachment"
DELETE_ATTACHMENT_PERMISSION = "delete_transaction_attachment"

# Scan status values (simple string enum stored as VARCHAR(20))
SCAN_STATUS_PENDING = "pending"
SCAN_STATUS_SCANNING = "scanning"
SCAN_STATUS_CLEAN = "clean"
SCAN_STATUS_INFECTED = "infected"
SCAN_STATUS_ERROR = "error"

SCAN_STATUS_VALUES = frozenset(
    (
        SCAN_STATUS_PENDING,
        SCAN_STATUS_SCANNING,
        SCAN_STATUS_CLEAN,
        SCAN_STATUS_INFECTED,
        SCAN_STATUS_ERROR,
    )
)

# MIME type whitelist. Not env-configurable — changing this is a code-level
# decision because it is a security boundary.
#
# ``application/zip`` is accepted because users commonly attach bundled
# receipts or document packs. The archive is still streamed through clamd
# like every other upload — clamd scans nested entries automatically, so
# an infected file inside a zip is flagged exactly like a loose upload.
ALLOWED_MIME_TYPES: frozenset[str] = frozenset(
    (
        "text/plain",
        "text/csv",
        "text/markdown",
        "image/jpeg",
        "image/png",
        "image/gif",
        "image/webp",
        "application/pdf",
        "application/zip",
    )
)

# Extension -> canonical MIME map for filename-based fallback when the
# client's Content-Type header is missing or generic ("application/octet-stream").
EXTENSION_TO_MIME: dict[str, str] = {
    ".txt": "text/plain",
    ".csv": "text/csv",
    ".md": "text/markdown",
    ".markdown": "text/markdown",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
    ".zip": "application/zip",
}

# Audit action names for the semantic ATTACHMENT_QUARANTINED event emitted
# by the background scan job when clamd flags an upload.
ATTACHMENT_QUARANTINED = "attachment_quarantined"
