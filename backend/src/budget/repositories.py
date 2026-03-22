"""Budget domain repository classes."""

from sqlalchemy.ext.asyncio import AsyncSession
from src.budget.models import (
    Account,
    Budget,
    Category,
    CategoryGroup,
    RecurrentTransaction,
    Transaction,
)
from src.tenant.repositories import TenantableRepository


class AccountRepository(TenantableRepository[Account]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(Account, session, tenant_id)


class CategoryGroupRepository(TenantableRepository[CategoryGroup]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(CategoryGroup, session, tenant_id)


class CategoryRepository(TenantableRepository[Category]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(Category, session, tenant_id)


class TransactionRepository(TenantableRepository[Transaction]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(Transaction, session, tenant_id)


class RecurrentTransactionRepository(TenantableRepository[RecurrentTransaction]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(RecurrentTransaction, session, tenant_id)


class BudgetRepository(TenantableRepository[Budget]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(Budget, session, tenant_id)
