import asyncio
import json
import secrets
import string
from collections.abc import Callable
from functools import partial, wraps
from typing import Awaitable, ParamSpec, TypeVar

import resend
from src.settings import settings

P = ParamSpec("P")
R = TypeVar("R")

resend.api_key = settings.RESEND_API_KEY

ALPHA_NUM = string.ascii_letters + string.digits
SPECIAL_CHARS = ["@", "$", "%"]


def generate_secure_random_alphanum(length: int = 20) -> str:
    base = [secrets.choice(ALPHA_NUM) for _ in range(length)]
    specials = [secrets.choice(SPECIAL_CHARS) for _ in range(len(SPECIAL_CHARS))]
    password_chars = base + specials
    secrets.SystemRandom().shuffle(password_chars)  # Secure shuffle
    return "".join(password_chars)


def string_is_float(string: str) -> bool:
    try:
        float(string)
        return True
    except ValueError:
        return False


def string_is_date(string: str) -> bool:
    from datetime import date

    try:
        date.fromisoformat(string)
        return True
    except ValueError:
        return False


def string_is_list(string: str) -> bool:
    try:
        loaded_json = json.loads(string)
        return isinstance(loaded_json, list)
    except json.JSONDecodeError:
        return False


def make_async(func: Callable[P, R]) -> Callable[P, Awaitable[R]]:
    @wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        loop = asyncio.get_running_loop()
        pfunc = partial(func, *args, **kwargs)
        return await loop.run_in_executor(None, pfunc)

    return wrapper


EMAIL_SEND_TIMEOUT_SECONDS = 30


@make_async
def _send_email_sync(params: resend.Emails.SendParams) -> resend.Emails.SendResponse:
    return resend.Emails.send(params)


async def send_email(params: resend.Emails.SendParams) -> resend.Emails.SendResponse:
    return await asyncio.wait_for(
        _send_email_sync(params), timeout=EMAIL_SEND_TIMEOUT_SECONDS
    )
