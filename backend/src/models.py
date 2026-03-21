from datetime import UTC, datetime
from typing import Optional

from sqlalchemy import BigInteger, DateTime, Identity, func
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from src.constants import DB_NAMING_CONVENTION


class Base(AsyncAttrs, DeclarativeBase):
    """Base class for all ORM models with timestamps and soft delete."""

    __abstract__ = True

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(), primary_key=True, autoincrement=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), onupdate=func.now()
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None, index=True
    )

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(id={self.id})>"

    def soft_delete(self) -> None:
        """Mark the record as deleted by setting deleted_at timestamp."""
        self.deleted_at = datetime.now(UTC)

    def restore(self) -> None:
        """Restore the record by clearing the deleted_at timestamp."""
        self.deleted_at = None

    @property
    def is_deleted(self) -> bool:
        """Check if the record is soft deleted."""
        return self.deleted_at is not None


# Use Base metadata with naming convention
Base.metadata.naming_convention = DB_NAMING_CONVENTION
