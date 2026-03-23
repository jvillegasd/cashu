"""Recurrent transaction domain database models."""

from datetime import date
from typing import Optional

from sqlalchemy import Boolean, Date, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.tenant.models import TenantableBase


class RecurrentTransaction(TenantableBase):
    """Scheduled recurring payment or income."""

    __tablename__ = "recurrent_transaction"

    merchant: Mapped[str] = mapped_column(String(255), nullable=False)
    cadence: Mapped[str] = mapped_column(String(20), nullable=False)
    next_billing_date: Mapped[date] = mapped_column(Date, nullable=False)
    expected_amount: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    category_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("category.id"), nullable=True
    )
    account_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("account.id"), nullable=True
    )
    description: Mapped[str] = mapped_column(String(500), nullable=True, default="")
    notes: Mapped[str] = mapped_column(String(1000), nullable=True, default="")
    last_day_of_month: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    start_month: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    end_month: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    category: Mapped[Optional["Category"]] = relationship("Category", lazy="selectin")  # noqa: F821
    account: Mapped[Optional["Account"]] = relationship("Account", lazy="selectin")  # noqa: F821
