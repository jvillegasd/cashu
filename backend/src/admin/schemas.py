from typing import Any, Optional

from pydantic import ConfigDict, EmailStr, Field, field_validator
from src.auth.schemas import STRONG_PASSWORD_PATTERN
from src.schemas import Schema, UTCDatetime
from src.security.schemas import PermissionOut, RoleBasicInfo


class AdminMetricsOut(Schema):
    """System-wide KPI metrics for the admin dashboard."""

    total_users: int = Field(description="Total non-deleted users")
    active_users: int = Field(description="Users with recent activity (last 30 days)")
    total_tenants: int = Field(description="Total non-deleted tenants")
    total_transactions: int = Field(description="Total non-deleted transactions")
    total_accounts: int = Field(description="Total non-deleted accounts")
    total_budget_allocations: int = Field(
        description="Total non-deleted budget allocations"
    )


class AdminMetricsSnapshot(Schema):
    """Internal repository result for admin dashboard KPI totals."""

    model_config = ConfigDict(frozen=True)

    total_users: int
    active_users: int
    total_tenants: int
    total_transactions: int
    total_accounts: int
    total_budget_allocations: int


class UserGrowthPointOut(Schema):
    """Single data point for user growth chart."""

    date: str = Field(description="Date in YYYY-MM-DD format")
    count: int = Field(description="Number of new users on this date")


class UserGrowthPointRow(Schema):
    """Internal repository row for admin user growth queries."""

    model_config = ConfigDict(frozen=True)

    date: str
    count: int


class RecentActivityOut(Schema):
    """A recent system activity event derived from the audit log."""

    id: int
    action: str = Field(
        description="Audit action name, e.g. account_created or transaction_deleted"
    )
    resource_type: str
    resource_id: Optional[int] = None
    user_name: str
    tenant_name: Optional[str] = None
    details: Optional[dict[str, Any]] = None
    performed_at: UTCDatetime


class RecentActivityRow(Schema):
    """Internal repository row for admin recent activity queries."""

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    id: int
    action: str
    resource_type: str
    resource_id: Optional[int]
    fullname: Optional[str]
    tenant_name: Optional[str]
    details: Optional[dict[str, Any]]
    performed_at: UTCDatetime


class AdminUserOut(Schema):
    """Admin view of a user — includes tenant info and soft-delete status."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    fullname: str
    email: str
    role: Optional[RoleBasicInfo] = None
    tenant_id: int
    tenant_name: str
    email_verified_at: Optional[UTCDatetime] = None
    created_at: UTCDatetime
    deleted_at: Optional[UTCDatetime] = None


class AdminUserCreateIn(Schema):
    """Schema for creating a user directly from the admin panel."""

    fullname: str = Field(min_length=1, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role_id: int
    tenant_id: int

    @field_validator("password", mode="after")
    @classmethod
    def valid_password(cls, password: str) -> str:
        import re

        if not re.match(STRONG_PASSWORD_PATTERN, password):
            raise ValueError(
                "La contraseña debe contener al menos 8 caracteres, incluyendo "
                "1 letra minúscula, 1 letra mayúscula, 1 dígito y 1 carácter especial"
            )
        return password


class AdminUserUpdateIn(Schema):
    """Schema for updating a user from the admin panel."""

    fullname: Optional[str] = Field(default=None, min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    role_id: Optional[int] = None


class RoleWithPermissionsOut(Schema):
    """Role with its full list of assigned permissions."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    detailed_name: str
    description: Optional[str] = None
    permissions: list[PermissionOut]


class AdminRoleCreateIn(Schema):
    """Schema for creating a new role."""

    name: str = Field(min_length=1, max_length=100)
    detailed_name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=500)


class AdminRoleUpdateIn(Schema):
    """Schema for updating an existing role."""

    detailed_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=500)


class AdminPermissionCreateIn(Schema):
    """Schema for creating a new permission."""

    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)


class AdminPermissionUpdateIn(Schema):
    """Schema for updating an existing permission."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)
