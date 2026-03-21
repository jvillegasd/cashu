"""Tenant-related exception classes."""

from src.exceptions import BadRequest, Conflict, NotFound, PermissionDenied
from src.tenant.constants import ErrorCode


class TenantNotFound(NotFound):
    """Exception raised when a tenant is not found."""

    DETAIL = ErrorCode.TENANT_NOT_FOUND


class TenantAccessDenied(PermissionDenied):
    """Exception raised when access to a tenant is denied."""

    DETAIL = ErrorCode.TENANT_ACCESS_DENIED


class InvitationNotFound(NotFound):
    """Exception raised when an invitation is not found."""

    DETAIL = ErrorCode.INVITATION_NOT_FOUND


class InvitationExpired(BadRequest):
    """Exception raised when an invitation has expired."""

    DETAIL = ErrorCode.INVITATION_EXPIRED


class InvitationAlreadyUsed(BadRequest):
    """Exception raised when an invitation has already been used."""

    DETAIL = ErrorCode.INVITATION_ALREADY_USED


class UserAlreadyInTenant(BadRequest):
    """Exception raised when a user is already associated with a tenant."""

    DETAIL = ErrorCode.USER_ALREADY_IN_TENANT


class InvalidInvitationToken(BadRequest):
    """Exception raised when an invitation token is invalid."""

    DETAIL = ErrorCode.INVALID_INVITATION_TOKEN


class TenantNameTaken(Conflict):
    """Exception raised when a tenant name is already taken."""

    DETAIL = ErrorCode.TENANT_NAME_TAKEN
