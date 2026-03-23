"""Account domain database models."""

from sqlalchemy import Numeric, String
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
