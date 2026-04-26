"""Tenant-related Pydantic schemas."""

import re
from datetime import datetime
from typing import Optional

from pydantic import ConfigDict, EmailStr, Field, field_validator, model_validator
from src.auth.constants import BudgetPeriodType
from src.auth.schemas import STRONG_PASSWORD_PATTERN
from src.schemas import Schema, UTCDatetime, sanitize_input


class TenantBase(Schema):
    """Base schema for tenant fields"""

    name: str = Field(min_length=1, max_length=255, description="Tenant name")

    @field_validator("name", mode="before")
    @classmethod
    def sanitize_name(cls, v):
        if isinstance(v, str):
            return sanitize_input(v)
        return v


class TenantCreateIn(TenantBase):
    """Schema for tenant creation input"""

    pass


class TenantOut(TenantBase):
    """Schema for tenant output"""

    model_config = ConfigDict(**TenantBase.model_config, from_attributes=True)

    id: int = Field(description="Tenant ID")
    created_at: UTCDatetime = Field(description="Creation timestamp")
    updated_at: Optional[UTCDatetime] = Field(
        default=None, description="Last update timestamp"
    )


class TenantWithUserCreateIn(Schema):
    """Schema for creating tenant with owner user"""

    tenant: TenantCreateIn = Field(description="Tenant information")
    user_fullname: str = Field(
        min_length=1, max_length=255, description="User's full name"
    )
    user_email: str = Field(
        min_length=1, max_length=255, description="User's email address"
    )
    user_password: str = Field(
        min_length=8, max_length=128, description="User's password"
    )

    @field_validator("user_password", mode="after")
    @classmethod
    def validate_password_strength(cls, password: str) -> str:
        if not re.match(STRONG_PASSWORD_PATTERN, password):
            raise ValueError(
                "Password must contain at least one uppercase letter, one lowercase letter, "
                "one digit, and one special character."
            )
        return password

    accept_privacy_policy: bool = Field(
        default=False, description="User accepts the privacy policy"
    )
    accept_terms: bool = Field(
        default=False, description="User accepts the terms of service"
    )


class TenantWithUserOut(Schema):
    """Schema for tenant with user creation output"""

    tenant: TenantOut = Field(description="Created tenant information")
    user_id: int = Field(description="Created user ID")
    user_email: str = Field(description="Created user email")


# Tenant Invitation Schemas


class TenantInvitationCreateIn(Schema):
    """Schema for creating a tenant invitation"""

    email: EmailStr = Field(description="Email address to invite")


class TenantInvitationOut(Schema):
    """Schema for tenant invitation output"""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description="Invitation ID")
    email: str = Field(description="Invited email address")
    tenant_id: int = Field(description="Tenant ID")
    token: str = Field(description="Invitation token")
    is_used: bool = Field(description="Whether invitation has been used")
    accepted_at: Optional[UTCDatetime] = Field(
        default=None, description="When invitation was accepted"
    )
    expires_at: UTCDatetime = Field(description="When invitation expires")
    created_at: UTCDatetime = Field(description="Creation timestamp")


class TenantInvitationAcceptIn(Schema):
    """Schema for accepting tenant invitation"""

    token: str = Field(description="Invitation token")


class InvitationTokenData(Schema):
    """Schema for invitation JWT token data"""

    invitation_id: int = Field(description="Invitation ID")
    tenant_id: int = Field(description="Tenant ID")
    email: str = Field(description="Invited email")


class TenantSettingsOut(Schema):
    """Tenant-scoped budget configuration."""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description="Tenant ID")
    name: str = Field(description="Tenant name")
    budget_period_type: BudgetPeriodType = Field(
        description="Budget period type (monthly, days)"
    )
    budget_period_anchor: UTCDatetime | None = Field(
        default=None, description="Anchor date for period calculation (ISO 8601)"
    )
    budget_period_interval: int = Field(description="Period interval multiplier")


class TenantSettingsUpdateIn(Schema):
    """Update payload for tenant-scoped budget configuration."""

    budget_period_type: BudgetPeriodType | None = Field(
        default=None, description="Budget period type"
    )
    budget_period_anchor: datetime | None = Field(
        default=None, description="Anchor date for period calculation"
    )
    budget_period_interval: int | None = Field(
        default=None, ge=1, le=365, description="Period interval multiplier"
    )

    @model_validator(mode="after")
    def validate_period_anchor_required(self) -> "TenantSettingsUpdateIn":
        """Require an anchor when switching to a non-monthly period type."""
        fields_set = self.model_fields_set
        if (
            "budget_period_type" in fields_set
            and self.budget_period_type
            and self.budget_period_type != "monthly"
        ):
            anchor_set = (
                "budget_period_anchor" in fields_set
                and self.budget_period_anchor is not None
            )
            if not anchor_set:
                raise ValueError(
                    "budget_period_anchor is required when setting a "
                    "non-monthly period type"
                )
        return self
