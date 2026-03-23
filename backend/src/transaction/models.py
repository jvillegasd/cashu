"""Transaction domain database models."""

from datetime import date
from typing import Optional

from sqlalchemy import Boolean, Date, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.tenant.models import TenantableBase


class Transaction(TenantableBase):
    """A single financial movement."""

    __tablename__ = "transaction"

    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    payee: Mapped[str] = mapped_column(String(255), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    notes: Mapped[str] = mapped_column(String(1000), nullable=True, default="")
    is_income: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    account_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("account.id"), nullable=False
    )
    category_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("category.id"), nullable=True
    )
    recurrent_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("recurrent_transaction.id"), nullable=True
    )

    account: Mapped["Account"] = relationship("Account", lazy="selectin")  # noqa: F821
    category: Mapped[Optional["Category"]] = relationship("Category", lazy="selectin")  # noqa: F821
    recurrent: Mapped[Optional["RecurrentTransaction"]] = relationship(  # noqa: F821
        "RecurrentTransaction", lazy="selectin"
    )
