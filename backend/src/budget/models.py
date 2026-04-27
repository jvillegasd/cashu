"""Budget domain database models."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Computed,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
)
from sqlalchemy import text as sa_text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.auth.constants import BudgetPeriodType
from src.budget.constants import (
    DEFAULT_BUDGET_NAME,
    DEFAULT_PRIMARY_CURRENCY,
    BudgetBaseIncomeMode,
    BudgetRolloverType,
)
from src.models import Base
from src.tenant.models import TenantableBase

if TYPE_CHECKING:
    from src.category.models import Category


class Budget(TenantableBase):
    """A tenant's budget configuration."""

    __tablename__ = "budget"
    __table_args__ = (
        Index(
            "uq_budget_tenant_active",
            "tenant_id",
            unique=True,
            postgresql_where=sa_text("deleted_at IS NULL"),
        ),
    )

    name: Mapped[str] = mapped_column(
        String(120), nullable=False, default=DEFAULT_BUDGET_NAME
    )
    period_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=BudgetPeriodType.MONTHLY.value,
        server_default=BudgetPeriodType.MONTHLY.value,
    )
    period_anchor: Mapped[date | None] = mapped_column(Date, nullable=True)
    period_interval: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    base_income_mode: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=BudgetBaseIncomeMode.EXPECTED.value,
        server_default=BudgetBaseIncomeMode.EXPECTED.value,
    )
    starts_on: Mapped[date] = mapped_column(Date, nullable=False)
    primary_currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default=DEFAULT_PRIMARY_CURRENCY,
        server_default=DEFAULT_PRIMARY_CURRENCY,
    )
    # Right edge of the materialized rolling window. The nightly cron skips
    # tenants whose ``last_extended_through`` already covers the current
    # right-edge, turning the steady-state run into a SELECT-only no-op.
    # Cleared on period-grid changes (period_type/anchor/interval) so the
    # next cron re-materializes against the new grid.
    last_extended_through: Mapped[date | None] = mapped_column(Date, nullable=True)

    categories: Mapped[list["BudgetCategory"]] = relationship(
        "BudgetCategory", back_populates="budget", lazy="selectin"
    )
    periods: Mapped[list["BudgetPeriod"]] = relationship(
        "BudgetPeriod", back_populates="budget", lazy="selectin"
    )


class BudgetCategory(Base):
    """Category membership and per-budget category settings."""

    __tablename__ = "budget_category"
    __table_args__ = (
        Index(
            "uq_budget_category_budget_category_active",
            "budget_id",
            "category_id",
            unique=True,
            postgresql_where=sa_text("deleted_at IS NULL"),
        ),
        Index("ix_budget_category_budget", "budget_id"),
    )

    budget_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("budget.id", ondelete="CASCADE"), nullable=False
    )
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("category.id", ondelete="CASCADE"), nullable=False
    )
    rollover_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=BudgetRolloverType.NONE.value,
        server_default=BudgetRolloverType.NONE.value,
    )
    rollover_start_period_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("budget_period.id", ondelete="SET NULL"), nullable=True
    )
    display_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=sa_text("true")
    )

    budget: Mapped["Budget"] = relationship("Budget", back_populates="categories")
    category: Mapped["Category"] = relationship("Category", lazy="selectin")
    rollover_start_period: Mapped["BudgetPeriod | None"] = relationship(
        "BudgetPeriod", foreign_keys=[rollover_start_period_id], lazy="selectin"
    )


class BudgetPeriod(Base):
    """A materialized period for a budget."""

    __tablename__ = "budget_period"
    __table_args__ = (
        Index(
            "uq_budget_period_budget_start_active",
            "budget_id",
            "period_start",
            unique=True,
            postgresql_where=sa_text("deleted_at IS NULL"),
        ),
        Index("ix_budget_period_budget_start", "budget_id", "period_start"),
    )

    budget_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("budget.id", ondelete="CASCADE"), nullable=False
    )
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)

    budget: Mapped["Budget"] = relationship("Budget", back_populates="periods")
    allocations: Mapped[list["BudgetCategoryAllocation"]] = relationship(
        "BudgetCategoryAllocation", back_populates="budget_period", lazy="selectin"
    )


class BudgetCategoryAllocation(Base):
    """Per-period, per-budget-category allocation totals."""

    __tablename__ = "budget_category_allocation"
    __table_args__ = (
        Index(
            "uq_budget_category_allocation_active",
            "budget_period_id",
            "budget_category_id",
            unique=True,
            postgresql_where=sa_text("deleted_at IS NULL"),
        ),
        Index(
            "ix_budget_category_allocation_category_period",
            "budget_category_id",
            "budget_period_id",
        ),
    )

    budget_period_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("budget_period.id", ondelete="CASCADE"), nullable=False
    )
    budget_category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("budget_category.id", ondelete="CASCADE"), nullable=False
    )
    budgeted: Mapped[Decimal] = mapped_column(
        Numeric(19, 4), nullable=False, default=0, server_default="0"
    )
    activity: Mapped[Decimal] = mapped_column(
        Numeric(19, 4), nullable=False, default=0, server_default="0"
    )
    recurring_activity: Mapped[Decimal] = mapped_column(
        Numeric(19, 4), nullable=False, default=0, server_default="0"
    )
    other_activity: Mapped[Decimal] = mapped_column(
        Numeric(19, 4), nullable=False, default=0, server_default="0"
    )
    carryover_in: Mapped[Decimal] = mapped_column(
        Numeric(19, 4), nullable=False, default=0, server_default="0"
    )
    available: Mapped[Decimal] = mapped_column(
        Numeric(19, 4),
        Computed("budgeted + activity + carryover_in", persisted=True),
        nullable=False,
    )

    budget_period: Mapped["BudgetPeriod"] = relationship(
        "BudgetPeriod", back_populates="allocations", lazy="selectin"
    )
    budget_category: Mapped["BudgetCategory"] = relationship(
        "BudgetCategory", lazy="selectin"
    )
