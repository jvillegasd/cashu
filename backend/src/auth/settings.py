import os

from pydantic_settings import BaseSettings, SettingsConfigDict
from src.auth.constants import (
    ACCESS_TOKEN_EXP_TIME_IN_SECONDS,
    DAY_IN_SECONDS,
    RESET_PASSWORD_TOKEN_EXP_TIME_IN_SECONDS,
    VERIFICATION_TOKEN_EXP_TIME_IN_SECONDS,
)


class AuthSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=os.path.join(os.getcwd(), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    JWT_ALG: str
    JWT_SECRET: str
    JWT_EXP: int = ACCESS_TOKEN_EXP_TIME_IN_SECONDS

    REFRESH_TOKEN_KEY: str = "refresh_token"
    REFRESH_TOKEN_EXP: int = DAY_IN_SECONDS * 21  # 21 days

    RESET_PASSWORD_TOKEN_EXP: int = RESET_PASSWORD_TOKEN_EXP_TIME_IN_SECONDS

    SECURE_COOKIES: bool = True

    MAX_ACTIVE_SESSIONS_PER_USER: int = 5  # Maximum active sessions per user

    VERIFICATION_TOKEN_EXP: int = VERIFICATION_TOKEN_EXP_TIME_IN_SECONDS

    FEATURE_FLAG_WELCOME_EMAIL: bool = False
    FEATURE_FLAG_REGISTRATION: bool = False
    FEATURE_FLAG_EMAIL_VERIFICATION: bool = False

    LOGIN_RATE_LIMIT: str = "5/minute"
    REGISTRATION_RATE_LIMIT: str = "3/minute"
    PASSWORD_RESET_RATE_LIMIT: str = "3/minute"
    VERIFICATION_RESEND_RATE_LIMIT: str = "3/minute"


auth_settings = AuthSettings()  # type: ignore[call-arg]
