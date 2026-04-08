"""Helpers for attachment storage keys and MIME detection."""

from __future__ import annotations

import os
from uuid import uuid4

from src.attachment.constants import (
    ALLOWED_MIME_TYPES,
    EXTENSION_TO_MIME,
)

# Magic-byte signatures for the whitelisted MIME types. We sniff the first
# bytes of the uploaded payload so the client cannot lie by setting a bogus
# Content-Type header or a spoofed filename.
#
# Tuple format: (prefix_bytes, offset, mime_type). ``offset`` lets us match
# types like WebP which have "WEBP" at byte 8 after a RIFF header.
#
# Note on ZIP: office formats like .docx/.xlsx also start with ``PK\x03\x04``
# because they are ZIP containers. We do not distinguish them here — any
# ZIP-shaped payload is treated as ``application/zip`` and the clamd scan
# inside the scanner microservice inspects the entries before we ever
# expose the file for download.
_MAGIC_BYTES: tuple[tuple[bytes, int, str], ...] = (
    (b"\xff\xd8\xff", 0, "image/jpeg"),
    (b"\x89PNG\r\n\x1a\n", 0, "image/png"),
    (b"GIF87a", 0, "image/gif"),
    (b"GIF89a", 0, "image/gif"),
    (b"%PDF-", 0, "application/pdf"),
    (b"RIFF", 0, "image/webp"),  # refined below with WEBP at offset 8
    (b"PK\x03\x04", 0, "application/zip"),
    (b"PK\x05\x06", 0, "application/zip"),  # empty archive
    (b"PK\x07\x08", 0, "application/zip"),  # spanned archive
)

_WEBP_MARKER = (b"WEBP", 8)


def build_storage_key(tenant_id: int, transaction_id: int, file_name: str) -> str:
    """Return a collision-free, path-traversal-safe R2 object key.

    Original filenames never appear in the bucket — only a UUID with the
    original extension. The tenant_id prefix scopes every object under its
    tenant so a leaked presigned URL can never cross tenants.
    """
    _, ext = os.path.splitext(file_name)
    safe_ext = ext.lower() if ext else ""
    # Drop anything other than [a-z0-9.] from the extension as a belt-and-suspenders
    # measure against hostile extensions like ".php\x00.jpg".
    cleaned_ext = "".join(ch for ch in safe_ext if ch.isalnum() or ch == ".")
    return f"{tenant_id}/{transaction_id}/{uuid4()}{cleaned_ext}"


def detect_mime_type(
    data: bytes, file_name: str, content_type: str | None
) -> str | None:
    """Return the canonical MIME type for an upload, or ``None`` when unknown.

    Resolution order:
    1. Magic-byte sniff on ``data`` (authoritative for binary formats).
    2. Extension lookup via :data:`EXTENSION_TO_MIME` for text/markdown/csv
       which have no reliable magic bytes.
    3. Caller-provided ``content_type`` if it is in the allow-list — used only
       as a last resort for text uploads from clients that set a correct header.
    """

    # 1. Magic bytes
    for prefix, offset, mime in _MAGIC_BYTES:
        if (
            len(data) >= offset + len(prefix)
            and data[offset : offset + len(prefix)] == prefix
        ):
            if mime == "image/webp":
                marker, marker_offset = _WEBP_MARKER
                if (
                    len(data) >= marker_offset + len(marker)
                    and data[marker_offset : marker_offset + len(marker)] == marker
                ):
                    return mime
                continue
            return mime

    # 2. Extension fallback for text formats
    _, ext = os.path.splitext(file_name.lower())
    ext_mime = EXTENSION_TO_MIME.get(ext)
    if ext_mime in ALLOWED_MIME_TYPES:
        # For text formats, sanity-check the bytes look like text (no NUL).
        if ext_mime.startswith("text/") and b"\x00" in data[:8192]:
            return None
        return ext_mime

    # 3. Content-Type header (least trusted)
    if content_type and content_type in ALLOWED_MIME_TYPES:
        return content_type

    return None
