"""Tests for storage key generation and MIME detection helpers."""

import pytest
from src.attachment.storage import build_storage_key, detect_mime_type

# ── Key generation ───────────────────────────────────────────


class TestBuildStorageKey:
    def test_scopes_key_under_tenant_and_transaction(self):
        key = build_storage_key(tenant_id=5, transaction_id=42, file_name="r.pdf")
        assert key.startswith("5/42/")
        assert key.endswith(".pdf")

    def test_strips_path_traversal_payloads(self):
        key = build_storage_key(
            tenant_id=1,
            transaction_id=2,
            file_name="../../../etc/passwd",
        )
        assert "../" not in key
        assert key.startswith("1/2/")

    def test_is_unique_per_call(self):
        first = build_storage_key(tenant_id=1, transaction_id=1, file_name="a.png")
        second = build_storage_key(tenant_id=1, transaction_id=1, file_name="a.png")
        assert first != second


# ── MIME detection ───────────────────────────────────────────


class TestDetectMimeType:
    @pytest.mark.parametrize(
        ("data", "expected"),
        [
            (b"\xff\xd8\xff\xe0JFIF", "image/jpeg"),
            (b"\x89PNG\r\n\x1a\nrest", "image/png"),
            (b"GIF89a...", "image/gif"),
            (b"%PDF-1.7\nrest", "application/pdf"),
            (b"PK\x03\x04\x14\x00rest", "application/zip"),
            (b"PK\x05\x06\x00\x00empty", "application/zip"),
        ],
    )
    def test_detects_binary_types_from_magic_bytes(
        self, data: bytes, expected: str
    ) -> None:
        assert detect_mime_type(data, file_name="x", content_type=None) == expected

    def test_zip_via_extension_fallback(self) -> None:
        # Some tools write ZIPs without the standard PK signature prefix at
        # byte 0 — extension fallback catches them via ``application/zip``
        # in ALLOWED_MIME_TYPES.
        assert (
            detect_mime_type(
                b"PK\x03\x04\x14\x00\x00", file_name="bundle.zip", content_type=None
            )
            == "application/zip"
        )

    def test_detects_webp_with_riff_and_webp_marker(self) -> None:
        data = b"RIFF\x00\x00\x00\x00WEBPVP8 ..."
        assert detect_mime_type(data, file_name="img.webp", content_type=None) == (
            "image/webp"
        )

    def test_rejects_riff_without_webp_marker(self) -> None:
        data = b"RIFFxxxxAVI LIST"
        assert detect_mime_type(data, file_name="movie.avi", content_type=None) is None

    def test_text_via_extension(self) -> None:
        assert (
            detect_mime_type(
                b"plain text content", file_name="notes.txt", content_type=None
            )
            == "text/plain"
        )

    def test_csv_via_extension(self) -> None:
        assert (
            detect_mime_type(b"a,b,c\n1,2,3\n", file_name="file.csv", content_type=None)
            == "text/csv"
        )

    def test_rejects_text_with_null_bytes(self) -> None:
        assert (
            detect_mime_type(
                b"hello\x00world", file_name="notes.txt", content_type=None
            )
            is None
        )

    def test_returns_none_for_unknown_extensions(self) -> None:
        assert (
            detect_mime_type(b"random-bytes", file_name="thing.xyz", content_type=None)
            is None
        )

    def test_content_type_header_last_resort(self) -> None:
        # Extension unknown, no magic bytes, but header is in the allow-list.
        assert (
            detect_mime_type(
                b"some text",
                file_name="readme",
                content_type="text/plain",
            )
            == "text/plain"
        )

    def test_content_type_header_outside_allow_list_is_ignored(self) -> None:
        assert (
            detect_mime_type(
                b"random",
                file_name="thing",
                content_type="application/x-msdownload",
            )
            is None
        )
