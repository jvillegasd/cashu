"""Recurrent transaction domain repository."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.recurrent.models import RecurrentPayment, RecurrentTransaction
from src.tenant.repositories import TenantableRepository


class RecurrentTransactionRepository(TenantableRepository[RecurrentTransaction]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(RecurrentTransaction, session, tenant_id)


class RecurrentPaymentRepository(TenantableRepository[RecurrentPayment]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__(RecurrentPayment, session, tenant_id)

    async def find_by_recurrent_ids_and_cycle(
        self,
        recurrent_ids: list[int],
        cycle_start: date,
        cycle_end: date,
    ) -> list[RecurrentPayment]:
        """Batch lookup: find all payments for given recurrent IDs within a cycle range."""
        if not recurrent_ids:
            return []
        stmt = (
            select(RecurrentPayment)
            .where(
                RecurrentPayment.recurrent_id.in_(recurrent_ids),
                RecurrentPayment.cycle_start >= cycle_start,
                RecurrentPayment.cycle_end <= cycle_end,
                RecurrentPayment.deleted_at.is_(None),
                RecurrentPayment.tenant_id == self._tenant_id,
            )
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def find_by_transaction_id(self, transaction_id: int) -> RecurrentPayment | None:
        """Find payment record by linked transaction."""
        stmt = (
            select(RecurrentPayment)
            .where(
                RecurrentPayment.transaction_id == transaction_id,
                RecurrentPayment.deleted_at.is_(None),
                RecurrentPayment.tenant_id == self._tenant_id,
            )
        )
        result = await self._session.execute(stmt)
        return result.scalars().first()

    async def delete_by_transaction_id(self, transaction_id: int) -> None:
        """Soft-delete payment record by transaction ID."""
        payment = await self.find_by_transaction_id(transaction_id)
        if payment:
            await self.delete_by_id(payment.id)
