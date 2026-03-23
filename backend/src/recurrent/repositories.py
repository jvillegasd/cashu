"""Recurrent transaction domain repository."""

from sqlalchemy.ext.asyncio import AsyncSession
from src.recurrent.models import RecurrentTransaction
from src.tenant.repositories import TenantableRepository


class RecurrentTransactionRepository(TenantableRepository[RecurrentTransaction]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(RecurrentTransaction, session, tenant_id)
