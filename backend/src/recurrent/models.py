"""Recurrent transaction domain database models."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Date, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.tenant.models import TenantableBase

if TYPE_CHECKING:
    from src.account.models import Account
    from src.category.models import Category
    from src.transaction.models import Transaction


class RecurrentTransaction(TenantableBase):
    """Scheduled recurring payment or income."""

    __tablename__ = "recurrent_transaction"

    merchant: Mapped[str] = mapped_column(String(255), nullable=False)
    cadence: Mapped[str] = mapped_column(String(20), nullable=False)
    anchor_date: Mapped[date] = mapped_column(Date, nullable=False)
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
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    category: Mapped[Optional["Category"]] = relationship("Category", lazy="selectin")  # noqa: F821
    account: Mapped[Optional["Account"]] = relationship("Account", lazy="selectin")  # noqa: F821


class RecurrentPayment(TenantableBase):
    """Tracks payment status for a single billing cycle."""

    __tablename__ = "recurrent_payment"
    __table_args__ = (
        UniqueConstraint("recurrent_id", "cycle_start", name="uq_recurrent_cycle"),
    )

    recurrent_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("recurrent_transaction.id"), nullable=False, index=True
    )
    transaction_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("transaction.id"), nullable=False
    )
    cycle_start: Mapped[date] = mapped_column(Date, nullable=False)
    cycle_end: Mapped[date] = mapped_column(Date, nullable=False)

    recurrent: Mapped["RecurrentTransaction"] = relationship(
        "RecurrentTransaction", lazy="selectin"
    )
    transaction: Mapped["Transaction"] = relationship("Transaction", lazy="selectin")  # noqa: F821
