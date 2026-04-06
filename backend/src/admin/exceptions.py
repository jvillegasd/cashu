from src.admin.constants import ErrorCode
from src.exceptions import BadRequest, Conflict, NotFound, PermissionDenied


class AdminUserNotFound(NotFound):
    DETAIL = ErrorCode.USER_NOT_FOUND


class AdminRoleNotFound(NotFound):
    DETAIL = ErrorCode.ROLE_NOT_FOUND


class AdminTenantNotFound(NotFound):
    DETAIL = ErrorCode.TENANT_NOT_FOUND


class AdminPermissionNotFound(NotFound):
    DETAIL = ErrorCode.PERMISSION_NOT_FOUND


class CannotDeleteProtectedRole(PermissionDenied):
    DETAIL = ErrorCode.CANNOT_DELETE_PROTECTED_ROLE


class PermissionAlreadyAssigned(Conflict):
    DETAIL = ErrorCode.PERMISSION_ALREADY_ASSIGNED


class CannotDeleteOwnAccount(BadRequest):
    DETAIL = ErrorCode.CANNOT_DELETE_OWN_ACCOUNT


class AdminEmailTaken(Conflict):
    DETAIL = ErrorCode.EMAIL_TAKEN


class AdminPermissionNameTaken(Conflict):
    DETAIL = ErrorCode.PERMISSION_NAME_TAKEN


class PermissionInUse(BadRequest):
    DETAIL = ErrorCode.PERMISSION_IN_USE
