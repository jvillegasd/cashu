"""Account domain database models."""

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column
from src.tenant.models import TenantableBase


class Account(TenantableBase):
    """Financial account (bank, credit card, investment, loan)."""

    __tablename__ = "account"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # cash, credit, investment, loan
    balance: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active"
    )  # active, closed
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    closed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
