"""Attachment domain settings — R2 storage, malware scanner, and upload limits."""

import os

from pydantic_settings import BaseSettings, SettingsConfigDict


class AttachmentSettings(BaseSettings):
    """Environment-driven configuration for transaction attachments.

    R2 credentials target a Cloudflare R2 bucket in production. In local
    development ``R2_ENDPOINT_URL`` points at the MinIO container declared in
    ``docker-compose.yml`` (``http://minio:9000``) so the same boto3 code path
    works offline.
    """

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.getcwd(), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # S3-compatible object storage (Cloudflare R2 in prod, MinIO in dev)
    R2_ENDPOINT_URL: str = "http://minio:9000"
    R2_ACCESS_KEY_ID: str = "minioadmin"
    R2_SECRET_ACCESS_KEY: str = "minioadmin"
    R2_BUCKET_NAME: str = "cashu-attachments"
    R2_REGION: str = "auto"

    # Short-lived presigned GET URLs handed to the frontend for downloads
    PRESIGNED_URL_TTL_SECONDS: int = 300
    # Shorter TTL for presigned GET URLs minted for the scanner worker.
    # The worker fetches the object immediately after calling the internal
    # presign endpoint, so a tight window reduces the blast radius of any
    # leaked URL without affecting user-facing downloads.
    SCANNER_PRESIGN_TTL_SECONDS: int = 120

    # Upload limits
    MAX_ATTACHMENT_SIZE_MB: int = 10
    MAX_ATTACHMENTS_PER_TRANSACTION: int = 5

    # Malware scanner microservice
    #
    # The scanner is a standalone FastAPI service (jvillegasd/cashu-malware-
    # scanner) that accepts uploads, enqueues scan jobs in arq/Redis, and
    # posts an HMAC-signed webhook when the verdict is ready. This backend
    # is the webhook receiver. See src/attachment/webhooks.py. The webhook
    # *destination* URL is configured on the scanner side (it has exactly
    # one trusted caller on the internal network), so cashu only needs the
    # enqueue URL, the API key, and the shared HMAC secret.
    MALWARE_SCANNER_URL: str = "http://scanner-api:8001"
    MALWARE_SCANNER_TIMEOUT_SECONDS: int = 30
    # Shared secret the scanner expects in the X-API-Key header when we
    # enqueue a job. Must match the scanner's SCANNER_API_KEY env.
    MALWARE_SCANNER_API_KEY: str = "change-me"
    # Shared bearer-ish token used by the scanner worker to fetch a fresh
    # presigned R2 download URL from Cashu immediately before scanning.
    MALWARE_SCANNER_INTERNAL_TOKEN: str = "change-me"
    # Shared secret used by the scanner to HMAC-sign outbound webhook
    # callbacks. Must match the scanner's CALLBACK_SECRET env. The webhook
    # handler verifies the X-Signature header before trusting the body.
    MALWARE_SCANNER_CALLBACK_SECRET: str = "change-me"
    # How long a signed webhook is accepted after its ``X-Timestamp`` — any
    # further and we reject it as a replay.
    MALWARE_SCANNER_CALLBACK_MAX_AGE_SECONDS: int = 300

    @property
    def max_attachment_size_bytes(self) -> int:
        return self.MAX_ATTACHMENT_SIZE_MB * 1024 * 1024


attachment_settings = AttachmentSettings()
