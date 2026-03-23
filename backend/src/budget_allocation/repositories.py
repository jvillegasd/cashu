"""Budget allocation domain repository."""

from sqlalchemy.ext.asyncio import AsyncSession
from src.budget_allocation.models import Budget
from src.tenant.repositories import TenantableRepository


class BudgetRepository(TenantableRepository[Budget]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(Budget, session, tenant_id)
