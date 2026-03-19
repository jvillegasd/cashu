from src.auth.constants import ErrorCode
from src.exceptions import Conflict, NotAuthenticated


class AuthRequired(NotAuthenticated):
    DETAIL = ErrorCode.AUTHENTICATION_REQUIRED


class InvalidToken(NotAuthenticated):
    DETAIL = ErrorCode.INVALID_TOKEN


class InvalidCredentials(NotAuthenticated):
    DETAIL = ErrorCode.INVALID_CREDENTIALS


class EmailTaken(Conflict):
    DETAIL = ErrorCode.EMAIL_TAKEN


class RefreshTokenNotValid(NotAuthenticated):
    DETAIL = ErrorCode.REFRESH_TOKEN_NOT_VALID


class RateLimitExceeded(NotAuthenticated):
    DETAIL = ErrorCode.RATE_LIMIT_EXCEEDED


class AccountLocked(NotAuthenticated):
    DETAIL = ErrorCode.ACCOUNT_LOCKED
