"""Transaction domain repository."""

from sqlalchemy.ext.asyncio import AsyncSession
from src.tenant.repositories import TenantableRepository
from src.transaction.models import Transaction


class TransactionRepository(TenantableRepository[Transaction]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(Transaction, session, tenant_id)
