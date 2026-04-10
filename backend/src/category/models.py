"""Category domain database models."""

from datetime import date
from typing import Optional

from sqlalchemy import Boolean, Date, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.tenant.models import TenantableBase


class CategoryGroup(TenantableBase):
    """Category group container."""

    __tablename__ = "category_group"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=True, default="")
    treat_as_income: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    hidden: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    categories: Mapped[list["Category"]] = relationship(
        "Category", back_populates="category_group", lazy="selectin"
    )


class Category(TenantableBase):
    """Expense or income classification."""

    __tablename__ = "category"
    __table_args__ = (
        Index("ix_category_tenant_group", "tenant_id", "category_group_id"),
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=True, default="")
    treat_as_income: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    hidden: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    category_group_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("category_group.id"), nullable=True
    )
    rollover_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="none", server_default="none"
    )
    rollover_start_month: Mapped[Optional[date]] = mapped_column(
        Date, nullable=True, default=None
    )

    category_group: Mapped[Optional["CategoryGroup"]] = relationship(
        "CategoryGroup", back_populates="categories", lazy="selectin"
    )
