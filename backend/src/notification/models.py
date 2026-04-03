from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column
from src.tenant.models import TenantableBase


class Notification(TenantableBase):
    """In-app notification scoped to a tenant and targeted to a user."""

    __tablename__ = "notification"
    __table_args__ = (
        Index(
            "ix_notification_user_unread",
            "user_id",
            "is_read",
            "deleted_at",
        ),
        Index(
            "ix_notification_user_created",
            "user_id",
            "created_at",
            "deleted_at",
        ),
        Index(
            "ix_notification_dedup",
            "user_id",
            "dedup_key",
            unique=True,
            postgresql_where="deleted_at IS NULL AND dedup_key IS NOT NULL",
        ),
    )

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("auth_user.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    icon: Mapped[str] = mapped_column(String(50), nullable=False)
    icon_color: Mapped[str] = mapped_column(String(50), nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    read_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    reference_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    reference_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    dedup_key: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
