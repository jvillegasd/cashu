"""Budget allocation domain database models."""

from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    UniqueConstraint,
    func,
)
from sqlalchemy import text as sa_text  # noqa: I001
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.tenant.models import TenantableBase

if TYPE_CHECKING:
    from src.category.models import Category


class Budget(TenantableBase):
    """Budget allocation for a category in a specific month."""

    __tablename__ = "budget"
    __table_args__ = (
        Index(
            "uq_budget_month_category_tenant_active",
            "month",
            "category_id",
            "tenant_id",
            unique=True,
            postgresql_where=sa_text("deleted_at IS NULL"),
        ),
        Index("ix_budget_tenant_month", "tenant_id", "month"),
    )

    month: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    budgeted: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False, default=0)
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("category.id"), nullable=False
    )

    category: Mapped["Category"] = relationship("Category", lazy="selectin")  # noqa: F821


class BudgetCarryover(TenantableBase):
    """Derived rollover snapshot for a category at the end of a period."""

    __tablename__ = "budget_carryover"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "category_id",
            "period_start",
            name="uq_budget_carryover_tenant_category_period",
        ),
        Index(
            "ix_budget_carryover_tenant_category_period_desc",
            "tenant_id",
            "category_id",
            "period_start",
        ),
    )

    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("category.id"), nullable=False
    )
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    accumulated: Mapped[float] = mapped_column(
        Numeric(19, 4), nullable=False, default=0
    )
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    category: Mapped["Category"] = relationship("Category", lazy="selectin")  # noqa: F821


class BudgetPoolBalance(TenantableBase):
    """Tenant-wide general-pool ledger snapshot for a single period."""

    __tablename__ = "budget_pool_balance"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "period_start",
            name="uq_budget_pool_balance_tenant_period",
        ),
        Index(
            "ix_budget_pool_balance_tenant_period_desc",
            "tenant_id",
            "period_start",
        ),
    )

    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    deposits: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False, default=0)
    withdrawals: Mapped[float] = mapped_column(
        Numeric(19, 4), nullable=False, default=0
    )
    carryover_in: Mapped[float] = mapped_column(
        Numeric(19, 4), nullable=False, default=0
    )
    carryover_out: Mapped[float] = mapped_column(
        Numeric(19, 4), nullable=False, default=0
    )
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
