"""Category domain repositories."""

from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession
from src.category.models import Category, CategoryGroup
from src.constants import BRACKET_OPERATORS
from src.pagination import PaginationResult
from src.schemas import QueryFilter
from src.tenant.repositories import TenantableRepository

if TYPE_CHECKING:
    from src.audit.context import AuditContext


class CategoryGroupRepository(TenantableRepository[CategoryGroup]):
    def __init__(
        self,
        session: AsyncSession,
        tenant_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(
            CategoryGroup, session, tenant_id, audit_context=audit_context
        )

    async def find_visible(self) -> PaginationResult[CategoryGroup]:
        """Return all non-hidden category groups."""
        filters = [
            QueryFilter(
                field_name="hidden",
                operation=BRACKET_OPERATORS["[eq]"],
                value=False,
            ),
        ]
        return await self.find_all(filters=filters)


class CategoryRepository(TenantableRepository[Category]):
    def __init__(
        self,
        session: AsyncSession,
        tenant_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(Category, session, tenant_id, audit_context=audit_context)

    async def find_ungrouped_visible(self) -> PaginationResult[Category]:
        """Return all non-hidden categories that have no group."""
        filters = [
            QueryFilter(
                field_name="hidden",
                operation=BRACKET_OPERATORS["[eq]"],
                value=False,
            ),
            QueryFilter(
                field_name="category_group_id",
                operation=BRACKET_OPERATORS["[is_null]"],
                value=True,
            ),
        ]
        return await self.find_all(filters=filters)
