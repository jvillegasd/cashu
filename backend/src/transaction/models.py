"""Transaction domain database models."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Date, ForeignKey, Index, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.tenant.models import TenantableBase

if TYPE_CHECKING:
    from src.account.models import Account
    from src.category.models import Category
    from src.exchange_rate.models import ExchangeRate
    from src.recurrent.models import RecurrentTransaction


class Transaction(TenantableBase):
    """A single financial movement."""

    __tablename__ = "transaction"
    __table_args__ = (
        Index("ix_transaction_tenant_date", "tenant_id", "date"),
        Index(
            "ix_transaction_tenant_category_date", "tenant_id", "category_id", "date"
        ),
        Index("ix_transaction_tenant_account", "tenant_id", "account_id"),
    )

    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    payee: Mapped[str] = mapped_column(String(255), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    notes: Mapped[str] = mapped_column(String(1000), nullable=True, default="")
    account_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("account.id"), nullable=False
    )
    category_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("category.id"), nullable=True
    )
    recurrent_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("recurrent_transaction.id"), nullable=True
    )
    exchange_rate_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("exchange_rate.id"), nullable=True
    )
    exchange_rate_value: Mapped[Optional[float]] = mapped_column(
        Numeric(19, 10), nullable=True
    )

    account: Mapped["Account"] = relationship("Account", lazy="selectin")  # noqa: F821
    category: Mapped[Optional["Category"]] = relationship("Category", lazy="selectin")  # noqa: F821
    recurrent: Mapped[Optional["RecurrentTransaction"]] = relationship(  # noqa: F821
        "RecurrentTransaction", lazy="selectin"
    )
    exchange_rate: Mapped[Optional["ExchangeRate"]] = relationship(  # noqa: F821
        "ExchangeRate", lazy="selectin"
    )
