"""Budget domain database models."""

from datetime import date
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
    ForeignKey,
    Integer,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.tenant.models import TenantableBase


class Account(TenantableBase):
    """Financial account (bank, credit card, investment, loan)."""

    __tablename__ = "account"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)  # cash, credit, investment, loan
    balance: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")  # active, closed


class CategoryGroup(TenantableBase):
    """Category group container."""

    __tablename__ = "category_group"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=True, default="")
    treat_as_income: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    hidden: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Relationships
    categories: Mapped[list["Category"]] = relationship(
        "Category", back_populates="category_group", lazy="selectin"
    )


class Category(TenantableBase):
    """Expense or income classification."""

    __tablename__ = "category"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=True, default="")
    treat_as_income: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    hidden: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    category_group_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("category_group.id"), nullable=True
    )

    # Relationships
    category_group: Mapped[Optional["CategoryGroup"]] = relationship(
        "CategoryGroup", back_populates="categories", lazy="selectin"
    )


class RecurrentTransaction(TenantableBase):
    """Scheduled recurring payment or income."""

    __tablename__ = "recurrent_transaction"

    merchant: Mapped[str] = mapped_column(String(255), nullable=False)
    cadence: Mapped[str] = mapped_column(String(20), nullable=False)  # weekly, monthly, quarterly, yearly
    next_billing_date: Mapped[date] = mapped_column(Date, nullable=False)
    expected_amount: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")  # active, pending
    category_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("category.id"), nullable=True
    )
    account_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("account.id"), nullable=True
    )
    description: Mapped[str] = mapped_column(String(500), nullable=True, default="")
    notes: Mapped[str] = mapped_column(String(1000), nullable=True, default="")
    last_day_of_month: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    start_month: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    end_month: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    # Relationships
    category: Mapped[Optional["Category"]] = relationship("Category", lazy="selectin")
    account: Mapped[Optional["Account"]] = relationship("Account", lazy="selectin")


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

    # Relationships
    account: Mapped["Account"] = relationship("Account", lazy="selectin")
    category: Mapped[Optional["Category"]] = relationship("Category", lazy="selectin")
    recurrent: Mapped[Optional["RecurrentTransaction"]] = relationship(
        "RecurrentTransaction", lazy="selectin"
    )


class Budget(TenantableBase):
    """Budget allocation for a category in a specific month."""

    __tablename__ = "budget"

    month: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    budgeted: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False, default=0)
    activity: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False, default=0)
    available: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False, default=0)
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("category.id"), nullable=False
    )

    # Relationships
    category: Mapped["Category"] = relationship("Category", lazy="selectin")
