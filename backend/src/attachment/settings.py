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

    # Upload limits
    MAX_ATTACHMENT_SIZE_MB: int = 10
    MAX_ATTACHMENTS_PER_TRANSACTION: int = 5

    # Malware scanner microservice
    MALWARE_SCANNER_URL: str = "http://scanner:8001"
    MALWARE_SCANNER_TIMEOUT_SECONDS: int = 30

    @property
    def max_attachment_size_bytes(self) -> int:
        return self.MAX_ATTACHMENT_SIZE_MB * 1024 * 1024


attachment_settings = AttachmentSettings()
