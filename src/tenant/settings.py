import os

from pydantic_settings import BaseSettings, SettingsConfigDict


class TenantSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=os.path.join(os.getcwd(), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Feature flags
    FEATURE_FLAG_TENANT_INVITATION_EMAIL: bool = True

    # Invitation expiration settings (in minutes)
    # Default: 10080 minutes = 7 days (recommended for production)
    # Common values: 60 (1 hour), 1440 (1 day), 10080 (7 days), 43200 (30 days)
    INVITATION_EXPIRATION_MINUTES: int = 10080


tenant_settings = TenantSettings()  # type: ignore[call-arg]
