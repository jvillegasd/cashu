"""Exchange rate domain Pydantic schemas."""

from datetime import date as date_type
from typing import Optional

from src.schemas import Schema


class CurrencyOut(Schema):
    code: str
    name: str


class ExchangeRateOut(Schema):
    currency: str
    rate: float
    date: date_type


class LatestRatesOut(Schema):
    date: Optional[date_type] = None
    rates: list[ExchangeRateOut]
