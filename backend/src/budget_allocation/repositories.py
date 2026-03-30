"""Budget allocation domain repository."""

from datetime import date
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
from src.budget_allocation.models import Budget
from src.constants import BRACKET_OPERATORS
from src.schemas import QueryFilter
from src.tenant.repositories import TenantableRepository


class BudgetRepository(TenantableRepository[Budget]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(Budget, session, tenant_id)

    async def find_by_month_and_category(
        self, month: date, category_id: int
    ) -> Optional[Budget]:
        filters = [
            QueryFilter(
                field_name="month",
                operation=BRACKET_OPERATORS["[eq]"],
                value=month,
            ),
            QueryFilter(
                field_name="category_id",
                operation=BRACKET_OPERATORS["[eq]"],
                value=category_id,
            ),
        ]
        return await self.find_one(filters=filters)
