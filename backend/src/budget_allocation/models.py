"""Budget allocation domain database models."""

from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.tenant.models import TenantableBase


class Budget(TenantableBase):
    """Budget allocation for a category in a specific month."""

    __tablename__ = "budget"
    __table_args__ = (
        UniqueConstraint("month", "category_id", "tenant_id", name="uq_budget_month_category_tenant"),
    )

    month: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    budgeted: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False, default=0)
    activity: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False, default=0)
    available: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False, default=0)
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("category.id"), nullable=False
    )

    category: Mapped["Category"] = relationship("Category", lazy="selectin")  # noqa: F821
