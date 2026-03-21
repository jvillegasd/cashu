from src.exceptions import NotFound, PermissionDenied
from src.security.constants import ErrorCode


class AuthorizationFailed(PermissionDenied):
    DETAIL = ErrorCode.AUTHORIZATION_FAILED

    def __init__(self, message: str | None = None):
        super().__init__()
        if message:
            self.detail = message


class SecurityRoleNotFound(NotFound):
    DETAIL = ErrorCode.SECURITY_ROLE_NOT_FOUND


class WrongSecurityRole(PermissionDenied):
    DETAIL = ErrorCode.WRONG_SECURITY_ROLE
