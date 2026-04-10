from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.auth.security import check_password
from src.models import Base
from src.notification.constants import (
    DEFAULT_BUDGET_ALERT_CRITICAL_PCT,
    DEFAULT_BUDGET_ALERT_WARNING_PCT,
)

if TYPE_CHECKING:
    from src.security.models import SecurityRole
    from src.tenant.models import Tenant

VALID_LANGUAGES = ("en", "es")


class AuthUser(Base):
    """Auth user model representing system users."""

    __tablename__ = "auth_user"

    fullname: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    password: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    role_id: Mapped[int] = mapped_column(
        ForeignKey("security_role.id", ondelete="RESTRICT"), nullable=False
    )
    tenant_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("tenant.id"),
        nullable=False,
        index=True,
    )
    email_verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
    privacy_policy_accepted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
    terms_accepted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
    privacy_policy_version: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, default=None
    )

    # Relationships
    role: Mapped["SecurityRole"] = relationship(
        "SecurityRole", back_populates="users", lazy="selectin"
    )
    tenant: Mapped["Tenant"] = relationship("Tenant")
    refresh_tokens: Mapped[List["AuthRefreshToken"]] = relationship(
        "AuthRefreshToken", back_populates="user"
    )

    def check_password(self, password: str) -> bool:
        """Check if the provided password matches the user's hashed password."""
        return check_password(password, self.password)

    def __repr__(self) -> str:
        return f"AuthUser(id={self.id!r}, fullname={self.fullname!r}, email={self.email!r}, tenant_id={self.tenant_id!r})"


class AuthRefreshToken(Base):
    """Auth refresh token model for JWT refresh tokens."""

    __tablename__ = "auth_refresh_token"

    uuid: Mapped[str] = mapped_column(UUID, unique=True, nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("auth_user.id", ondelete="CASCADE"), nullable=False
    )
    refresh_token: Mapped[str] = mapped_column(String, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    # Relationships
    user: Mapped["AuthUser"] = relationship("AuthUser", back_populates="refresh_tokens")

    def __repr__(self) -> str:
        return f"AuthRefreshToken(uuid={self.uuid!r}, user_id={self.user_id!r})"


class UserSetting(Base):
    """Per-user settings (language, budget preferences)."""

    __tablename__ = "user_setting"

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("auth_user.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    language: Mapped[str] = mapped_column(String(5), nullable=False, default="en")
    budget_name: Mapped[str] = mapped_column(
        String(100), nullable=False, default="Cashu"
    )
    primary_currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="USD"
    )
    supported_currencies: Mapped[list[str]] = mapped_column(
        ARRAY(String(3)), nullable=False, default=list
    )
    currency_locale: Mapped[str] = mapped_column(
        String(10), nullable=False, default="en-US"
    )
    base_income: Mapped[str] = mapped_column(
        String(20), nullable=False, default="expected"
    )
    theme: Mapped[str] = mapped_column(String(10), nullable=False, default="system")
    notify_payment_reminders: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    notify_transaction_events: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    notify_budget_alerts: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    notify_account_events: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    budget_alert_threshold_warning: Mapped[int] = mapped_column(
        Integer, nullable=False, default=DEFAULT_BUDGET_ALERT_WARNING_PCT
    )
    budget_alert_threshold_critical: Mapped[int] = mapped_column(
        Integer, nullable=False, default=DEFAULT_BUDGET_ALERT_CRITICAL_PCT
    )
    budget_period_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="monthly", server_default="monthly"
    )
    budget_period_anchor: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
    budget_period_interval: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )

    # Relationships
    user: Mapped["AuthUser"] = relationship("AuthUser")

    def __repr__(self) -> str:
        return f"UserSetting(user_id={self.user_id!r}, language={self.language!r})"
