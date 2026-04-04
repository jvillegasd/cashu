import os
from typing import Any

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


settings = Settings()  # type: ignore[call-arg]

app_configs: dict[str, Any] = {
    "title": settings.TITLE,
    "description": settings.DESCRIPTION,
    "version": settings.VERSION,
    "contact": settings.CONTACT,
}
if not settings.API_ENV.is_debug:
    app_configs["openapi_url"] = None  # hide docs
