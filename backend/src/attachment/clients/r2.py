"""Async Cloudflare R2 (S3-compatible) client wrapper.

All object-storage traffic for attachments goes through this module. The
backend also points it at a MinIO container in local development so boto3
stays the only code path to maintain.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

import aioboto3
from botocore.exceptions import ClientError
from src.attachment.exceptions import AttachmentStorageError
from src.attachment.settings import AttachmentSettings, attachment_settings

logger = logging.getLogger(__name__)


class R2Client:
    """Thin async wrapper around aioboto3 for the attachments bucket.

    Each public method opens a short-lived client via ``aioboto3.Session``
    which matches aioboto3's recommended usage pattern — the session is
    lightweight, and reusing a single long-lived client across requests
    creates connection-pool headaches inside an async app server.
    """

    def __init__(self, settings: AttachmentSettings | None = None) -> None:
        self._settings = settings or attachment_settings
        self._session = aioboto3.Session()

    def _client(self):
        """Return an async context manager yielding an s3 client."""
        return self._session.client(
            "s3",
            endpoint_url=self._settings.R2_ENDPOINT_URL,
            aws_access_key_id=self._settings.R2_ACCESS_KEY_ID,
            aws_secret_access_key=self._settings.R2_SECRET_ACCESS_KEY,
            region_name=self._settings.R2_REGION,
        )

    @property
    def bucket(self) -> str:
        return self._settings.R2_BUCKET_NAME

    async def upload(self, key: str, data: bytes, content_type: str) -> None:
        """Upload ``data`` under ``key`` to the configured bucket."""
        try:
            async with self._client() as client:
                await client.put_object(
                    Bucket=self.bucket,
                    Key=key,
                    Body=data,
                    ContentType=content_type,
                )
        except ClientError as exc:
            logger.error("R2 upload failed for key=%s: %s", key, exc)
            raise AttachmentStorageError() from exc

    async def delete(self, key: str) -> None:
        """Delete the object at ``key``. Swallows "not found" as success."""
        try:
            async with self._client() as client:
                await client.delete_object(Bucket=self.bucket, Key=key)
        except ClientError as exc:
            # S3 delete_object is idempotent — a missing object is not an
            # error. Log and continue.
            error_code = exc.response.get("Error", {}).get("Code")
            if error_code in {"NoSuchKey", "404"}:
                return
            logger.error("R2 delete failed for key=%s: %s", key, exc)
            raise AttachmentStorageError() from exc

    async def download(self, key: str) -> bytes:
        """Return the object bytes at ``key``. Used by the background scan
        job when it needs to re-read a file it did not receive directly."""
        try:
            async with self._client() as client:
                response = await client.get_object(Bucket=self.bucket, Key=key)
                async with response["Body"] as stream:
                    return await stream.read()
        except ClientError as exc:
            logger.error("R2 download failed for key=%s: %s", key, exc)
            raise AttachmentStorageError() from exc

    async def get_presigned_download_url(
        self,
        key: str,
        ttl: int | None = None,
        filename: str | None = None,
    ) -> tuple[str, datetime]:
        """Return ``(url, expires_at)`` for a short-lived GET presigned URL.

        ``filename`` is used to set ``Content-Disposition`` so browsers
        suggest the original filename on download rather than the UUID key.
        """
        expires_in = ttl or self._settings.PRESIGNED_URL_TTL_SECONDS
        params: dict[str, str] = {"Bucket": self.bucket, "Key": key}
        if filename:
            # Simple ASCII fallback; RFC5987-encoded variant is out of scope
            # for v1 and botocore handles unicode in ResponseContentDisposition.
            params["ResponseContentDisposition"] = f'attachment; filename="{filename}"'

        try:
            async with self._client() as client:
                url = await client.generate_presigned_url(
                    "get_object", Params=params, ExpiresIn=expires_in
                )
        except ClientError as exc:
            logger.error("R2 presign failed for key=%s: %s", key, exc)
            raise AttachmentStorageError() from exc

        expires_at = datetime.now(UTC) + timedelta(seconds=expires_in)
        return url, expires_at
