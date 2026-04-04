"""Budget allocation domain database models."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, Index, Integer, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.tenant.models import TenantableBase

if TYPE_CHECKING:
    from src.category.models import Category


class Budget(TenantableBase):
    """Budget allocation for a category in a specific month."""

    __tablename__ = "budget"
    __table_args__ = (
        UniqueConstraint(
            "month", "category_id", "tenant_id", name="uq_budget_month_category_tenant"
        ),
        Index("ix_budget_tenant_month", "tenant_id", "month"),
    )

    month: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    budgeted: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False, default=0)
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("category.id"), nullable=False
    )

    category: Mapped["Category"] = relationship("Category", lazy="selectin")  # noqa: F821
