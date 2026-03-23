"""Account domain repository."""

from sqlalchemy.ext.asyncio import AsyncSession
from src.account.models import Account
from src.tenant.repositories import TenantableRepository


class AccountRepository(TenantableRepository[Account]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(Account, session, tenant_id)
