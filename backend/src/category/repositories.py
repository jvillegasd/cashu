"""Category domain repositories."""

from sqlalchemy.ext.asyncio import AsyncSession
from src.category.models import Category, CategoryGroup
from src.tenant.repositories import TenantableRepository


class CategoryGroupRepository(TenantableRepository[CategoryGroup]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(CategoryGroup, session, tenant_id)


class CategoryRepository(TenantableRepository[Category]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(Category, session, tenant_id)
