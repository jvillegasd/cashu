"""Exchange rate domain database models."""

from datetime import date

from sqlalchemy import Date, Index, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from src.models import Base


class ExchangeRate(Base):
    """Daily exchange rate relative to EUR (ECB base currency).

    Rates are fetched from the Frankfurter API (ECB data).
    EUR always has rate=1.0. To convert currency A to B:
        converted = amount * (rate_B / rate_A)

    Weekend/holiday gaps are filled with the previous business day's rate,
    so queries can use simple equi-joins without date fallback logic.
    """

    __tablename__ = "exchange_rate"
    __table_args__ = (
        UniqueConstraint("currency", "date", name="uq_exchange_rate_currency_date"),
        Index("ix_exchange_rate_date_currency", "date", "currency"),
    )

    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    rate: Mapped[float] = mapped_column(Numeric(19, 10), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
