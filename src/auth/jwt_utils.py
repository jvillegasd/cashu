from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from src.auth.exceptions import AuthRequired, InvalidCredentials, InvalidToken
from src.auth.schemas import JWTData, UserOut
from src.auth.settings import auth_settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/tokens", auto_error=False)


def create_access_token(
    *,
    user: UserOut,
    expires_delta: timedelta = timedelta(seconds=auth_settings.JWT_EXP),
) -> str:
    """Create a JWT access token for the given user.

    Args:
        user: User object containing user information
        expires_delta: Token expiration time delta

    Returns:
        str: Encoded JWT token string

    Raises:
        ValueError: If user ID is invalid
        RuntimeError: If token encoding fails
    """
    if not user.id or user.id <= 0:
        raise ValueError("Invalid user ID for token creation")

    user_id = user.id
    now = datetime.now(UTC)

    jwt_data = {
        "sub": str(user_id),  # JWT library expects string for sub claim
        "exp": now + expires_delta,
        "iat": now,  # Add issued at claim
    }

    try:
        return jwt.encode(
            jwt_data, auth_settings.JWT_SECRET, algorithm=auth_settings.JWT_ALG
        )
    except Exception as e:
        raise RuntimeError(f"Failed to create access token: {e}") from e


def decode_access_token(jwt_token: str) -> JWTData:
    """Decode and validate JWT access token.

    Args:
        jwt_token: The JWT token string to decode

    Returns:
        JWTData: Decoded JWT data containing user ID

    Raises:
        InvalidToken: If token is malformed, expired, or invalid
        InvalidCredentials: If token payload is invalid or missing required fields
    """
    try:
        payload: dict[str, Any] = jwt.decode(
            jwt_token, auth_settings.JWT_SECRET, algorithms=[auth_settings.JWT_ALG]
        )

        user_id_str: str | None = payload.get("sub")
        if not user_id_str:
            raise InvalidCredentials()

        # Convert string back to int for our schema
        try:
            user_id = int(user_id_str)
        except (ValueError, TypeError) as e:
            raise InvalidCredentials() from e

    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError, jwt.PyJWTError) as e:
        raise InvalidToken() from e

    return JWTData(sub=user_id)


async def parse_jwt_user_data_optional(
    token: str = Depends(oauth2_scheme),
) -> JWTData | None:
    if not token:
        return None

    return decode_access_token(token)


async def parse_jwt_user_data(
    token: JWTData | None = Depends(parse_jwt_user_data_optional),
) -> JWTData:
    if not token:
        raise AuthRequired()

    return token
