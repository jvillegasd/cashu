import os
from typing import Any, Literal

from pydantic import PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict
from src.constants import Environment


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=os.path.join(os.getcwd(), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    TITLE: str
    DESCRIPTION: str
    CONTACT: dict[str, str] = {
        "name": "Johnny Villegas",
        "url": "https://github.com/jvillegasd",
        "email": "johnnyvillegaslrs@gmail.com",
    }
    VERSION: str

    SITE_DOMAIN: str

    DATABASE_URL: PostgresDsn

    API_PORT: int
    API_ENV: Environment = Environment.DEV

    RESEND_API_KEY: str
    RESEND_SENDER_EMAIL: str

    CORS_ORIGINS: list[str] = ["http://localhost:3000"]
    CORS_HEADERS: list[str] = ["*"]

    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 30

    # Concurrency cap for the nightly budget materialization fan-out. Pinned
    # well under ``DB_POOL_SIZE`` so concurrent tenant workers can't starve
    # the request path of connections. Raise after benchmarking against the
    # actual pool budget.
    BUDGET_MATERIALIZATION_CONCURRENCY: int = 10

    # When ``True``, audit context resolution honors the ``X-Forwarded-For``
    # and ``X-Real-IP`` request headers when determining the client IP. This
    # is the right behavior behind a trusted reverse proxy (Nginx, an ALB,
    # CloudFront), which strips inbound copies and sets a single authoritative
    # value. When ``False`` (the default) those headers are ignored entirely
    # and the IP comes from ``request.client.host`` only — clients that set
    # ``X-Forwarded-For`` themselves cannot spoof the audit log. Flip this on
    # in production deployments that actually run behind a trusted proxy.
    TRUSTED_PROXY_HEADERS: bool = False

    # Frankfurter API version. Default ``v2`` unlocks 169 currencies
    # (including COP, ARS, VND, and every Latin American peso) sourced from
    # 35 central banks. Flip to ``v1`` to fall back to ECB-only reference
    # rates (30 currencies) if the v2 beta regresses — restart required.
    FRANKFURTER_API_VERSION: Literal["v1", "v2"] = "v2"


settings = Settings()  # type: ignore[call-arg]

app_configs: dict[str, Any] = {
    "title": settings.TITLE,
    "description": settings.DESCRIPTION,
    "version": settings.VERSION,
    "contact": settings.CONTACT,
}
if not settings.API_ENV.is_debug:
    app_configs["openapi_url"] = None  # hide docs
