"""Unit tests for recurrent transaction domain schemas."""

from datetime import date

import pytest
from pydantic import ValidationError
from src.recurrent.schemas import (
    RecurrentTransactionCreateIn,
    RecurrentTransactionUpdateIn,
)


class TestRecurrentTransactionCreateIn:
    def test_valid_monthly(self):
        data = RecurrentTransactionCreateIn(
            merchant="Netflix",
            cadence="monthly",
            next_billing_date=date(2024, 4, 15),
            expected_amount=15.99,
        )
        assert data.merchant == "Netflix"
        assert data.cadence == "monthly"
        assert data.status == "active"
        assert data.last_day_of_month is False

    def test_all_cadences(self):
        for c in ("weekly", "monthly", "quarterly", "yearly"):
            data = RecurrentTransactionCreateIn(
                merchant="Test",
                cadence=c,
                next_billing_date=date(2024, 1, 1),
                expected_amount=10,
            )
            assert data.cadence == c

    def test_invalid_cadence_rejected(self):
        with pytest.raises(ValidationError):
            RecurrentTransactionCreateIn(
                merchant="Test",
                cadence="daily",
                next_billing_date=date(2024, 1, 1),
                expected_amount=10,
            )

    def test_invalid_status_rejected(self):
        with pytest.raises(ValidationError):
            RecurrentTransactionCreateIn(
                merchant="Test",
                cadence="monthly",
                next_billing_date=date(2024, 1, 1),
                expected_amount=10,
                status="cancelled",
            )

    def test_empty_merchant_rejected(self):
        with pytest.raises(ValidationError):
            RecurrentTransactionCreateIn(
                merchant="",
                cadence="monthly",
                next_billing_date=date(2024, 1, 1),
                expected_amount=10,
            )

    def test_optional_fields(self):
        data = RecurrentTransactionCreateIn(
            merchant="Rent",
            cadence="monthly",
            next_billing_date=date(2024, 4, 1),
            expected_amount=1500,
            category_id=5,
            account_id=1,
            last_day_of_month=True,
            start_month=date(2024, 1, 1),
            end_month=date(2024, 12, 1),
        )
        assert data.category_id == 5
        assert data.last_day_of_month is True
        assert data.start_month == date(2024, 1, 1)


class TestRecurrentTransactionUpdateIn:
    def test_all_none_by_default(self):
        data = RecurrentTransactionUpdateIn()
        assert data.merchant is None
        assert data.cadence is None

    def test_partial_update(self):
        data = RecurrentTransactionUpdateIn(expected_amount=20.0, status="pending")
        assert data.expected_amount == 20.0
        assert data.status == "pending"
