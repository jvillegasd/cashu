from typing import Any

from src.auth.settings import auth_settings
from src.settings import settings


def get_refresh_token_cookie_settings(
    refresh_token: str,
    expired: bool = False,
) -> dict[str, Any]:
    base_cookie = {
        "key": auth_settings.REFRESH_TOKEN_KEY,
        "httponly": True,
        "samesite": "none" if auth_settings.SECURE_COOKIES else "lax",
        "secure": auth_settings.SECURE_COOKIES,
        "domain": settings.SITE_DOMAIN,
        "path": "/",
    }
    if expired:
        return base_cookie

    return {
        **base_cookie,
        "value": refresh_token,
        "max_age": auth_settings.REFRESH_TOKEN_EXP,
    }
