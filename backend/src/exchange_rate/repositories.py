"""Exchange rate domain repository."""

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from src.exchange_rate.models import ExchangeRate
from src.repository import BaseRepository


class ExchangeRateRepository(BaseRepository[ExchangeRate]):
    __audit_skip__ = True

    def __init__(self, session: AsyncSession):
        super().__init__(ExchangeRate, session)

    async def get_rates_for_date(self, target_date: date) -> dict[str, Decimal]:
        """Get all currency rates for a specific date.

        Returns a dict mapping currency code to EUR-based rate.
        """
        stmt = select(ExchangeRate.currency, ExchangeRate.rate).where(
            ExchangeRate.date == target_date,
            ExchangeRate.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return {row.currency: Decimal(str(row.rate)) for row in result.all()}

    async def get_rate_for_currency_date(
        self, currency: str, target_date: date
    ) -> ExchangeRate | None:
        """Get a single exchange rate row for a currency on a specific date."""
        stmt = select(ExchangeRate).where(
            ExchangeRate.currency == currency,
            ExchangeRate.date == target_date,
            ExchangeRate.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_latest_date(self) -> date | None:
        """Get the most recent date with exchange rate data."""
        from sqlalchemy import func

        stmt = select(func.max(ExchangeRate.date)).where(
            ExchangeRate.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def bulk_upsert(self, target_date: date, rates: dict[str, Decimal]) -> None:
        """Insert or update exchange rates for a date.

        Uses PostgreSQL INSERT ... ON CONFLICT DO UPDATE for idempotency.
        """
        if not rates:
            return

        values = [
            {"currency": currency, "rate": rate, "date": target_date}
            for currency, rate in rates.items()
        ]

        stmt = pg_insert(ExchangeRate).values(values)
        stmt = stmt.on_conflict_do_update(
            constraint="uq_exchange_rate_currency_date",
            set_={"rate": stmt.excluded.rate},
        )
        await self._session.execute(stmt)
        await self._session.flush()
