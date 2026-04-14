from __future__ import annotations

import re
from datetime import datetime
from uuid import UUID

from pydantic import ConfigDict, EmailStr, Field, field_validator, model_validator
from src.auth.constants import VALID_THEMES, BaseIncome, BudgetPeriodType
from src.notification.constants import (
    DEFAULT_BUDGET_ALERT_CRITICAL_PCT,
    DEFAULT_BUDGET_ALERT_WARNING_PCT,
)
from src.schemas import Schema, UTCDatetime, sanitize_input
from src.security.schemas import RoleBasicInfo

STRONG_PASSWORD_PATTERN = re.compile(
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?])[A-Za-z\d!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]{8,128}$"
)


# Base schemas for shared fields
class UserBase(Schema):
    """Base schema for user fields"""

    fullname: str = Field(min_length=1, max_length=255, description="User's full name")
    email: EmailStr = Field(description="User's email address")

    @field_validator("fullname", mode="before")
    @classmethod
    def sanitize_fullname(cls, v):
        if isinstance(v, str):
            return sanitize_input(v)
        return v


class RefreshTokenBase(Schema):
    """Base schema for refresh token fields"""

    refresh_token: str = Field(
        min_length=1, max_length=255, description="Refresh token string"
    )
    expires_at: UTCDatetime = Field(description="Token expiration datetime")


class UserCreateIn(UserBase):
    """Schema for user creation input"""

    password: str = Field(min_length=8, max_length=128, description="User password")

    @field_validator("password", mode="after")
    @classmethod
    def valid_password(cls, password: str) -> str:
        if not re.match(STRONG_PASSWORD_PATTERN, password):
            raise ValueError(
                "La contraseña debe contener al menos "
                "8 caracteres, incluyendo "
                "1 letra minúscula, "
                "1 letra mayúscula, "
                "1 dígito y "
                "1 carácter especial"
            )
        return password


class UserCreateInvitationIn(Schema):
    """Schema for user creation with invitation token"""

    fullname: str = Field(min_length=1, max_length=255, description="User's full name")
    password: str = Field(min_length=8, max_length=128, description="User password")
    invitation_token: str = Field(description="Invitation token")

    @field_validator("fullname", mode="before")
    @classmethod
    def sanitize_fullname(cls, v):
        if isinstance(v, str):
            return sanitize_input(v)
        return v

    @field_validator("password", mode="after")
    @classmethod
    def valid_password(cls, password: str) -> str:
        if not re.match(STRONG_PASSWORD_PATTERN, password):
            raise ValueError(
                "La contraseña debe contener al menos "
                "8 caracteres, incluyendo "
                "1 letra minúscula, "
                "1 letra mayúscula, "
                "1 dígito y "
                "1 carácter especial"
            )
        return password


class UserUpdateIn(Schema):
    """Schema for user update input"""

    fullname: str | None = Field(
        default=None, min_length=1, max_length=255, description="User's full name"
    )
    email: EmailStr | None = Field(default=None, description="User's email address")
    role_id: int | None = Field(default=None, description="User's role ID")

    @field_validator("fullname", mode="before")
    @classmethod
    def sanitize_fullname(cls, v):
        if isinstance(v, str):
            return sanitize_input(v)
        return v


class UserLoginIn(Schema):
    """Schema for user login input"""

    email: EmailStr = Field(description="User's email address")
    password: str = Field(min_length=8, max_length=128, description="User's password")


class PasswordUpdateIn(Schema):
    """Schema for password update input"""

    new_password: str = Field(min_length=8, max_length=128, description="New password")

    @field_validator("new_password", mode="after")
    @classmethod
    def valid_password(cls, password: str) -> str:
        if not re.match(STRONG_PASSWORD_PATTERN, password):
            raise ValueError(
                "La contraseña debe contener al menos "
                "8 caracteres, incluyendo "
                "1 letra minúscula, "
                "1 letra mayúscula, "
                "1 dígito y "
                "1 carácter especial"
            )
        return password


class PasswordResetRequestIn(Schema):
    """Schema for password reset request input"""

    email: EmailStr = Field(description="User's email address")


class PasswordResetConfirmIn(Schema):
    """Schema for password reset confirmation input"""

    token: str = Field(description="Reset token")
    password: str = Field(min_length=8, max_length=128, description="New password")
    confirm_password: str = Field(description="Password confirmation")

    @field_validator("password", mode="after")
    def valid_password(cls, password: str) -> str:
        if not re.match(STRONG_PASSWORD_PATTERN, password):
            raise ValueError(
                "La contraseña debe contener al menos "
                "8 caracteres, incluyendo "
                "1 letra minúscula, "
                "1 letra mayúscula, "
                "1 dígito y "
                "1 carácter especial"
            )
        return password

    @model_validator(mode="after")
    def passwords_match(self) -> "PasswordResetConfirmIn":
        if self.password != self.confirm_password:
            raise ValueError("Las contraseñas no coinciden")
        return self


class RefreshTokenCreateIn(RefreshTokenBase):
    """Schema for refresh token creation input"""

    user_id: int = Field(description="ID of the user this token belongs to")
    uuid: UUID = Field(description="Unique identifier for the refresh token")


class UserOut(UserBase):
    """Schema for user output (public user information)"""

    model_config = ConfigDict(**UserBase.model_config, from_attributes=True)

    id: int = Field(description="User ID")
    role: RoleBasicInfo | None = Field(
        default=None, description="User's role information"
    )
    permissions: list[str] = Field(
        default_factory=list,
        description="Flat list of permission names granted by the user's role",
    )
    tenant_id: int = Field(description="Tenant ID")
    email_verified_at: UTCDatetime | None = Field(
        default=None, description="When the user's email was verified"
    )


class UserWithPasswordOut(UserOut):
    """Schema for user output with password (for authentication)"""

    model_config = ConfigDict(**UserOut.model_config)

    password: bytes = Field(description="User's hashed password")


class RefreshTokenOut(RefreshTokenBase):
    """Schema for refresh token output"""

    model_config = ConfigDict(**RefreshTokenBase.model_config, from_attributes=True)

    uuid: UUID = Field(description="Unique identifier for the refresh token")
    user_id: int = Field(description="ID of the user this token belongs to")


class AccessTokenOut(Schema):
    """Schema for access token output"""

    access_token: str = Field(description="JWT access token")
    refresh_token: str = Field(description="Refresh token")


class JWTData(Schema):
    """Schema for JWT token data"""

    user_id: int = Field(alias="sub", description="User ID from JWT subject")


class JWTDataWithPassword(JWTData):
    """Schema for JWT data with password (for password reset)"""

    password: str = Field(description="New password")


class UserSettingOut(Schema):
    """Schema for user settings output"""

    model_config = ConfigDict(from_attributes=True)

    language: str = Field(description="User's language (en, es)")
    budget_name: str = Field(description="Budget display name")
    primary_currency: str = Field(description="Primary currency code (e.g. USD)")
    supported_currencies: list[str] = Field(
        description="List of supported currency codes"
    )
    currency_locale: str = Field(
        description="Locale for currency formatting (e.g. en-US)"
    )
    base_income: BaseIncome = Field(
        default=BaseIncome.EXPECTED, description="How budgetable income is calculated"
    )
    theme: str = Field(default="system", description="UI theme (light, dark, system)")
    notify_payment_reminders: bool = Field(
        default=True, description="Enable payment reminder notifications"
    )
    notify_transaction_events: bool = Field(
        default=True, description="Enable transaction event notifications"
    )
    notify_budget_alerts: bool = Field(
        default=True, description="Enable budget alert notifications"
    )
    notify_account_events: bool = Field(
        default=True, description="Enable account event notifications"
    )
    budget_alert_threshold_warning: int = Field(
        default=DEFAULT_BUDGET_ALERT_WARNING_PCT,
        description="Budget utilization warning threshold (%)",
    )
    budget_alert_threshold_critical: int = Field(
        default=DEFAULT_BUDGET_ALERT_CRITICAL_PCT,
        description="Budget utilization critical threshold (%)",
    )
    budget_period_type: BudgetPeriodType = Field(
        default=BudgetPeriodType.MONTHLY,
        description="Budget period type (monthly, weekly, biweekly, custom_days)",
    )
    budget_period_anchor: UTCDatetime | None = Field(
        default=None, description="Anchor date for period calculation (ISO 8601)"
    )
    budget_period_interval: int = Field(
        default=1, description="Period interval multiplier"
    )


class UserSettingUpdateIn(Schema):
    """Schema for updating user settings"""

    language: str | None = Field(default=None, description="Language code (en, es)")
    budget_name: str | None = Field(
        default=None, max_length=100, description="Budget display name"
    )
    primary_currency: str | None = Field(
        default=None, max_length=3, description="Primary currency code"
    )
    supported_currencies: list[str] | None = Field(
        default=None, description="List of supported currency codes"
    )
    currency_locale: str | None = Field(
        default=None, max_length=10, description="Locale for currency formatting"
    )
    base_income: BaseIncome | None = Field(
        default=None, description="How budgetable income is calculated"
    )
    theme: str | None = Field(
        default=None, description="UI theme (light, dark, system)"
    )
    notify_payment_reminders: bool | None = Field(
        default=None, description="Enable payment reminder notifications"
    )
    notify_transaction_events: bool | None = Field(
        default=None, description="Enable transaction event notifications"
    )
    notify_budget_alerts: bool | None = Field(
        default=None, description="Enable budget alert notifications"
    )
    notify_account_events: bool | None = Field(
        default=None, description="Enable account event notifications"
    )
    budget_alert_threshold_warning: int | None = Field(
        default=None,
        ge=1,
        le=200,
        description="Budget utilization warning threshold (%)",
    )
    budget_alert_threshold_critical: int | None = Field(
        default=None,
        ge=1,
        le=200,
        description="Budget utilization critical threshold (%)",
    )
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
    def validate_period_anchor_required(self) -> "UserSettingUpdateIn":
        """Require anchor when switching to a non-monthly period type.

        Partial updates make it tricky to enforce "non-monthly ⇒ anchor
        must exist" against the stored row, but we can at least block
        the most common footgun: a payload that sets period_type to
        non-monthly without also supplying an anchor. The route layer
        still needs to handle users who previously saved an inconsistent
        state, but this plugs the UI-side regression path.
        """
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
                    "budget_period_anchor is required when setting a non-monthly period type"
                )
        return self

    @field_validator("language", mode="after")
    @classmethod
    def valid_language(cls, v: str | None) -> str | None:
        if v is not None and v not in ("en", "es"):
            raise ValueError("Language must be 'en' or 'es'")
        return v

    @field_validator("theme", mode="after")
    @classmethod
    def valid_theme(cls, v: str | None) -> str | None:
        if v is not None and v not in VALID_THEMES:
            raise ValueError(f"Theme must be one of {VALID_THEMES}")
        return v
