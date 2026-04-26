"""Tenant-related database models."""

from datetime import UTC, datetime, timedelta
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.models import Base
from src.tenant.settings import tenant_settings


class TenantableBase(Base):
    """Base class for tenant-aware models with tenant_id field."""

    __abstract__ = True

    tenant_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("tenant.id"), nullable=False, index=True
    )

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(id={self.id}, tenant_id={self.tenant_id})>"


class Tenant(Base):
    """Tenant model representing different tenants/organizations in the system."""

    __tablename__ = "tenant"

    name: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    budget_period_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="monthly", server_default="monthly"
    )
    budget_period_anchor: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
    budget_period_interval: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )

    def __repr__(self) -> str:
        return f"Tenant(id={self.id!r}, name={self.name!r})"


class TenantInvitation(TenantableBase):
    """Model for tenant invitations to track invitation lifecycle."""

    __tablename__ = "tenant_invitation"

    email: Mapped[str] = mapped_column(String, nullable=False, index=True)
    token: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    accepted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
    is_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: (
            datetime.now(UTC)
            + timedelta(minutes=tenant_settings.INVITATION_EXPIRATION_MINUTES)
        ),
    )

    # Relationships
    tenant: Mapped["Tenant"] = relationship("Tenant")

    def __repr__(self) -> str:
        return f"TenantInvitation(id={self.id!r}, email={self.email!r}, tenant_id={self.tenant_id!r}, is_used={self.is_used!r}, expires_at={self.expires_at!r})"

    @property
    def is_accepted(self) -> bool:
        """Check if the invitation has been accepted."""
        return self.accepted_at is not None and self.is_used

    @property
    def is_expired(self) -> bool:
        """Check if the invitation has expired."""
        return datetime.now(UTC) > self.expires_at

    def accept(self) -> None:
        """Accept the invitation by setting accepted_at timestamp."""
        self.accepted_at = datetime.now(UTC)
        self.is_used = True
